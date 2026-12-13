"""Product URL resolution orchestration and provenance persistence service."""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

import httpx
from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.connectors.registry import MarketplaceRegistry
from app.models.marketplace import MarketplaceRecord
from app.models.product import PriceSnapshot, Product, ProductListing, ResolutionLog
from app.schemas.product import NormalizedProduct, ProductResolveResponse
from app.services.url_detector import detect_marketplace_url


class ProductResolverService:
    """Coordinates URL validation, connector execution, and DB persistence."""

    def __init__(self, registry: MarketplaceRegistry) -> None:
        self.registry = registry

    async def resolve(
        self,
        raw_url: str,
        db: Optional[Session] = None,
        client: Optional[httpx.AsyncClient] = None,
    ) -> ProductResolveResponse:
        detected = detect_marketplace_url(raw_url, self.registry)
        response = await detected.connector.resolve_product(detected.validated_url, client=client)

        if db is not None:
            self._persist_resolution(db, response)

        return response

    def _persist_resolution(self, db: Session, response: ProductResolveResponse) -> None:
        """Persist audit log and, when live metadata is available, normalized listing + price snapshot."""
        try:
            self._ensure_marketplace_record(db, response.marketplace_code, response.marketplace_name)

            log_entry = ResolutionLog(
                submitted_url=response.normalized_url,
                marketplace_code=response.marketplace_code,
                external_product_id=response.external_product_id,
                connector_status=response.provenance.connector_status.value,
                data_source=response.provenance.data_source.value,
                message=response.message,
            )
            db.add(log_entry)

            if response.resolved and response.product is not None and response.product.external_product_id:
                self._upsert_listing_and_snapshot(db, response.product, response)

            db.commit()
        except SQLAlchemyError:
            db.rollback()
            raise

    def _ensure_marketplace_record(self, db: Session, marketplace_code: str, marketplace_name: str) -> None:
        """Ensure the parent marketplaces row exists (concurrency-safe via savepoint)."""
        if db.get(MarketplaceRecord, marketplace_code) is not None:
            return

        connector = self.registry.get_by_code(marketplace_code)
        try:
            with db.begin_nested():
                db.add(
                    MarketplaceRecord(
                        code=marketplace_code,
                        name=connector.name if connector else marketplace_name,
                        country_code=connector.country_code if connector else "IN",
                        currency=connector.currency if connector else "INR",
                        connector_status=connector.get_status().value if connector else "unavailable",
                        allowed_domains=list(connector.allowed_domains) if connector else [],
                    )
                )
                db.flush()
        except IntegrityError:
            # Concurrent worker already inserted this marketplace row.
            pass

    def _upsert_listing_and_snapshot(
        self,
        db: Session,
        normalized: NormalizedProduct,
        response: ProductResolveResponse,
    ) -> None:
        is_postgres = bool(db.bind is not None and db.bind.dialect.name == "postgresql")
        stmt = select(ProductListing).where(
            ProductListing.marketplace_code == normalized.marketplace_code,
            ProductListing.external_product_id == normalized.external_product_id,
        )
        if is_postgres:
            stmt = stmt.with_for_update()

        listing = db.execute(stmt).scalar_one_or_none()

        selling_price = normalized.price.selling_price if normalized.price else None
        special_price = normalized.price.special_price if normalized.price else None
        mrp = normalized.price.mrp if normalized.price else None
        effective_price = special_price if special_price is not None else selling_price
        has_valid_price = any(v is not None for v in (selling_price, special_price, mrp))
        currency = normalized.price.currency if (normalized.price and has_valid_price) else "INR"

        if listing is None:
            try:
                with db.begin_nested():
                    product = Product(
                        canonical_title=normalized.title,
                        brand=normalized.brand,
                        category_path=normalized.category_path,
                    )
                    db.add(product)
                    db.flush()

                    listing = ProductListing(
                        product_id=product.id,
                        marketplace_code=normalized.marketplace_code,
                        external_product_id=normalized.external_product_id or "",
                        canonical_url=normalized.canonical_url,
                        title=normalized.title,
                        brand=normalized.brand,
                        description=normalized.description,
                        image_url=normalized.image_urls[0] if normalized.image_urls else None,
                        currency=currency,
                        current_price=effective_price,
                        mrp=mrp,
                        in_stock=normalized.in_stock,
                        data_source=response.provenance.data_source.value,
                        connector_status=response.provenance.connector_status.value,
                        raw_metadata={
                            "key_specs": normalized.key_specs,
                            "offers": normalized.offers,
                            "image_urls": normalized.image_urls,
                        },
                        retrieved_at=response.provenance.retrieved_at,
                    )
                    db.add(listing)
                    db.flush()
            except IntegrityError:
                # Another concurrent transaction inserted the listing first; lock & merge safely.
                listing = db.execute(stmt).scalar_one()
                self._apply_listing_update(
                    listing,
                    normalized=normalized,
                    response=response,
                    currency=currency,
                    effective_price=effective_price,
                    mrp=mrp,
                    has_valid_price=has_valid_price,
                )
        else:
            self._apply_listing_update(
                listing,
                normalized=normalized,
                response=response,
                currency=currency,
                effective_price=effective_price,
                mrp=mrp,
                has_valid_price=has_valid_price,
            )

        if has_valid_price:
            latest_snapshot = db.execute(
                select(PriceSnapshot)
                .where(PriceSnapshot.listing_id == listing.id)
                .order_by(desc(PriceSnapshot.observed_at))
                .limit(1)
            ).scalar_one_or_none()

            if not _is_duplicate_snapshot(
                latest_snapshot,
                currency=currency,
                selling_price=selling_price,
                special_price=special_price,
                mrp=mrp,
                in_stock=normalized.in_stock,
            ):
                snapshot = PriceSnapshot(
                    listing_id=listing.id,
                    currency=currency,
                    selling_price=selling_price,
                    special_price=special_price,
                    mrp=mrp,
                    in_stock=normalized.in_stock,
                    data_source=response.provenance.data_source.value,
                    observed_at=response.provenance.retrieved_at,
                )
                db.add(snapshot)

    def _apply_listing_update(
        self,
        listing: ProductListing,
        *,
        normalized: NormalizedProduct,
        response: ProductResolveResponse,
        currency: str,
        effective_price: Optional[Decimal],
        mrp: Optional[Decimal],
        has_valid_price: bool,
    ) -> None:
        if normalized.canonical_url:
            listing.canonical_url = normalized.canonical_url
        if normalized.title is not None:
            listing.title = normalized.title
        if normalized.brand is not None:
            listing.brand = normalized.brand
        if normalized.description is not None:
            listing.description = normalized.description
        if normalized.image_urls:
            listing.image_url = normalized.image_urls[0]
        if has_valid_price:
            listing.currency = currency
        if effective_price is not None:
            listing.current_price = effective_price
        if mrp is not None:
            listing.mrp = mrp
        if normalized.in_stock is not None:
            listing.in_stock = normalized.in_stock

        listing.data_source = response.provenance.data_source.value
        listing.connector_status = response.provenance.connector_status.value

        existing_meta = listing.raw_metadata if isinstance(listing.raw_metadata, dict) else {}
        listing.raw_metadata = {
            "key_specs": normalized.key_specs if normalized.key_specs else existing_meta.get("key_specs", []),
            "offers": normalized.offers if normalized.offers else existing_meta.get("offers", []),
            "image_urls": normalized.image_urls if normalized.image_urls else existing_meta.get("image_urls", []),
        }
        listing.retrieved_at = response.provenance.retrieved_at

        if listing.product is not None:
            if normalized.title is not None:
                listing.product.canonical_title = normalized.title
            if normalized.brand is not None:
                listing.product.brand = normalized.brand
            if normalized.category_path is not None:
                listing.product.category_path = normalized.category_path


def _decimal_equal(a: Optional[Decimal], b: Optional[Decimal]) -> bool:
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    return a == b


def _is_duplicate_snapshot(
    latest: Optional[PriceSnapshot],
    *,
    currency: str,
    selling_price: Optional[Decimal],
    special_price: Optional[Decimal],
    mrp: Optional[Decimal],
    in_stock: Optional[bool],
) -> bool:
    if latest is None:
        return False
    return (
        latest.currency == currency
        and _decimal_equal(latest.selling_price, selling_price)
        and _decimal_equal(latest.special_price, special_price)
        and _decimal_equal(latest.mrp, mrp)
        and latest.in_stock == in_stock
    )
