"""Product URL resolution orchestration and provenance persistence service."""

from __future__ import annotations

from typing import Optional

import httpx
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.connectors.registry import MarketplaceRegistry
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
            log_entry = ResolutionLog(
                submitted_url=response.normalized_url,
                marketplace_code=response.marketplace_code,
                external_product_id=response.external_product_id,
                connector_status=response.provenance.connector_status.value,
                data_source=response.provenance.data_source.value,
                message=response.message[:512],
            )
            db.add(log_entry)

            if response.resolved and response.product is not None and response.product.external_product_id:
                self._upsert_listing_and_snapshot(db, response.product, response)

            db.commit()
        except SQLAlchemyError:
            db.rollback()
            raise

    def _upsert_listing_and_snapshot(
        self,
        db: Session,
        normalized: NormalizedProduct,
        response: ProductResolveResponse,
    ) -> None:
        stmt = select(ProductListing).where(
            ProductListing.marketplace_code == normalized.marketplace_code,
            ProductListing.external_product_id == normalized.external_product_id,
        )
        listing = db.execute(stmt).scalar_one_or_none()

        selling_price = normalized.price.selling_price if normalized.price else None
        special_price = normalized.price.special_price if normalized.price else None
        mrp = normalized.price.mrp if normalized.price else None
        effective_price = special_price if special_price is not None else selling_price
        currency = normalized.price.currency if normalized.price else "INR"

        if listing is None:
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
        else:
            listing.canonical_url = normalized.canonical_url
            listing.title = normalized.title
            listing.brand = normalized.brand
            listing.description = normalized.description
            listing.image_url = normalized.image_urls[0] if normalized.image_urls else None
            listing.currency = currency
            listing.current_price = effective_price
            listing.mrp = mrp
            listing.in_stock = normalized.in_stock
            listing.data_source = response.provenance.data_source.value
            listing.connector_status = response.provenance.connector_status.value
            listing.raw_metadata = {
                "key_specs": normalized.key_specs,
                "offers": normalized.offers,
                "image_urls": normalized.image_urls,
            }
            listing.retrieved_at = response.provenance.retrieved_at

        if normalized.price is not None:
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
