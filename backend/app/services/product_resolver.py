"""Product URL resolution orchestration and provenance persistence service."""

from __future__ import annotations

import asyncio
import re
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlsplit, urlunsplit

import httpx
from anyio import to_thread
from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.connectors.registry import MarketplaceRegistry
from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.core.shortlink import is_shortlink_host, resolve_short_link
from app.models.catalog import CuratedProduct
from app.models.marketplace import MarketplaceRecord
from app.models.product import PriceSnapshot, Product, ProductListing, ResolutionLog
from app.models.review import CustomerReview
from app.schemas.marketplace import ConnectorStatus
from app.schemas.product import (
    DataSourceType,
    NormalizedPrice,
    NormalizedProduct,
    ProductResolveResponse,
    ProvenanceMetadata,
    SeedEditorialDetails,
    SeedMarketplaceListingDetails,
    SeedPricePointRecord,
    SeedProductDetails,
    SeedReviewRecord,
    VideoInsightItem,
)
from app.services.price_analyzer import build_price_history_and_summary
from app.services.recommendation_engine import build_recommendation
from app.services.review_analyzer import analyze_user_reviews
from app.services.url_detector import detect_marketplace_url

logger = get_logger("services.product_resolver")


class ProductResolverService:
    """Coordinates URL validation, caching, connector execution, and DB persistence."""

    _in_flight_locks: Dict[Tuple[str, str], asyncio.Lock] = {}

    def __init__(self, registry: MarketplaceRegistry, settings: Optional[Settings] = None) -> None:
        self.registry = registry
        self._settings = settings

    @property
    def settings(self) -> Settings:
        return self._settings or getattr(self.registry, "settings", None) or get_settings()

    @classmethod
    def _get_lock(cls, marketplace_code: str, external_id: str) -> asyncio.Lock:
        key = (marketplace_code, external_id)
        lock = cls._in_flight_locks.get(key)
        if lock is None:
            lock = asyncio.Lock()
            cls._in_flight_locks[key] = lock
        return lock

    async def resolve(
        self,
        raw_url: str,
        db: Optional[Session] = None,
        client: Optional[httpx.AsyncClient] = None,
    ) -> ProductResolveResponse:
        started = time.monotonic()
        detected = detect_marketplace_url(raw_url, self.registry)
        connector = detected.connector
        validated_url = detected.validated_url

        external_id = connector.extract_product_id(validated_url)
        if is_shortlink_host(validated_url.hostname) and not external_id:
            validated_url = await resolve_short_link(
                validated_url,
                allowed_final_domains=connector.allowed_domains,
                client=client,
                timeout_seconds=min(self.settings.request_timeout_seconds, 5.0),
            )
            external_id = connector.extract_product_id(validated_url)

        # Exact seed_v2 database lookup BEFORE curated/live fallback (never fuzzy-matched)
        if db is not None:
            seed_response = await to_thread.run_sync(
                self._get_seed_v2_match_response,
                db,
                connector,
                validated_url.normalized_url,
                external_id,
            )
            if seed_response is not None:
                duration_ms = round((time.monotonic() - started) * 1000, 2)
                logger.info(
                    "Product resolution matched seed_v2 database",
                    extra={
                        "extra_fields": {
                            "marketplace": connector.code,
                            "product_id": seed_response.product_id,
                            "listing_id": seed_response.listing_id,
                            "status_code": seed_response.status_code,
                            "cached": False,
                            "duration_ms": duration_ms,
                        }
                    },
                )
                return seed_response

        # Exact curated catalogue lookup BEFORE generic live-connector fallback (never fuzzy-matched)
        if db is not None and external_id:
            curated_response = await to_thread.run_sync(
                self._get_curated_match_response,
                db,
                connector,
                validated_url.normalized_url,
                external_id,
            )
            if curated_response is not None:
                duration_ms = round((time.monotonic() - started) * 1000, 2)
                logger.info(
                    "Product resolution matched curated catalogue",
                    extra={
                        "extra_fields": {
                            "marketplace": connector.code,
                            "product_id": external_id,
                            "status_code": curated_response.status_code,
                            "cached": False,
                            "duration_ms": duration_ms,
                        }
                    },
                )
                return curated_response

        cache_ttl = self.settings.cache_ttl_seconds
        if db is not None and external_id and cache_ttl > 0:
            lock = self._get_lock(connector.code, external_id)
            async with lock:
                cached_response = await to_thread.run_sync(
                    self._get_cached_response,
                    db,
                    connector,
                    validated_url.normalized_url,
                    external_id,
                    cache_ttl,
                )
                if cached_response is not None:
                    duration_ms = round((time.monotonic() - started) * 1000, 2)
                    logger.info(
                        "Product resolution served from cache",
                        extra={
                            "extra_fields": {
                                "marketplace": connector.code,
                                "product_id": external_id,
                                "status_code": cached_response.status_code,
                                "cached": True,
                                "duration_ms": duration_ms,
                            }
                        },
                    )
                    return cached_response

                # Close any implicit read transaction before making the external API request.
                await to_thread.run_sync(db.rollback)
                response = await connector.resolve_product(validated_url, client=client)
                await to_thread.run_sync(self._persist_and_enrich, db, response)
        else:
            response = await connector.resolve_product(validated_url, client=client)
            if db is not None:
                await to_thread.run_sync(self._persist_and_enrich, db, response)
            else:
                self._enrich_without_db(response)

        duration_ms = round((time.monotonic() - started) * 1000, 2)
        logger.info(
            "Product resolution completed",
            extra={
                "extra_fields": {
                    "marketplace": response.marketplace_code,
                    "product_id": response.external_product_id,
                    "status_code": response.status_code,
                    "cached": False,
                    "duration_ms": duration_ms,
                }
            },
        )
        return response

    @staticmethod
    def _canonicalize_for_exact_match(raw_url: str) -> str:
        parts = urlsplit(raw_url.strip())
        path = parts.path.rstrip("/") or "/"
        return urlunsplit(("https", parts.netloc.lower(), path, parts.query, ""))

    @staticmethod
    def _extract_seed_token(marketplace_code: str, normalized_url: str, external_id: Optional[str]) -> Optional[str]:
        if external_id and external_id.strip():
            return external_id.strip().lower() if marketplace_code == "flipkart" else external_id.strip().upper()
        parts = urlsplit(normalized_url)
        if marketplace_code == "flipkart":
            pids = parse_qs(parts.query).get("pid")
            if pids and pids[0].strip():
                return pids[0].strip().upper()
            match = re.search(r"/p/(itm[a-zA-Z0-9]+)", parts.path, re.IGNORECASE)
            if match:
                return match.group(1).lower()
        elif marketplace_code == "amazon_in":
            match = re.search(r"/(?:dp|gp/product)/([A-Z0-9]{10})(?:[/?]|$)", parts.path, re.IGNORECASE)
            if match:
                return match.group(1).upper()
        return None

    @staticmethod
    def _to_seed_listing_schema(listing: ProductListing) -> SeedMarketplaceListingDetails:
        return SeedMarketplaceListingDetails(
            id=listing.id,
            product_id=listing.product_id,
            marketplace=listing.marketplace_code,
            country="IN",
            currency=listing.currency or "INR",
            product_url=listing.canonical_url,
            search_url=listing.search_url,
            current_price=listing.current_price,
            mrp=listing.mrp,
            discount_percent=listing.discount_percent,
            rating=listing.rating,
            rating_count=listing.rating_count,
            written_review_count=listing.written_review_count,
            availability_status=listing.availability_status,
            seller_name=listing.seller_name,
            checked_at=listing.checked_at or listing.retrieved_at,
            data_status=listing.data_status,
            listing_kind=listing.listing_kind,
            listing_url_status="verified_individual_product_url" if listing.canonical_url else "unverified_missing_product_url",
            price_status="snapshot_observed" if listing.current_price is not None else "unavailable",
            rating_status="snapshot_observed" if listing.rating is not None else "unavailable",
        )

    def _get_seed_v2_match_response(
        self,
        db: Session,
        connector,
        normalized_url: str,
        external_id: Optional[str],
    ) -> Optional[ProductResolveResponse]:
        """Exact normalized-URL or product-token lookup against seed_v2 listings (never fuzzy title matching)."""
        seed_listings = (
            db.execute(
                select(ProductListing).where(
                    ProductListing.is_seed_data.is_(True),
                    ProductListing.marketplace_code == connector.code,
                    ProductListing.listing_kind == "individual_product_listing",
                    ProductListing.canonical_url.is_not(None),
                )
            )
            .scalars()
            .all()
        )
        if not seed_listings:
            return None

        target_url = self._canonicalize_for_exact_match(normalized_url)
        matched_listing: Optional[ProductListing] = None

        # 1. Exact normalized product_url match
        for candidate in seed_listings:
            if candidate.canonical_url and self._canonicalize_for_exact_match(candidate.canonical_url) == target_url:
                matched_listing = candidate
                break

        # 2. Exact marketplace product token match (/p/itm... or ?pid= or ASIN)
        token = self._extract_seed_token(connector.code, normalized_url, external_id)
        if matched_listing is None and token:
            token_matches = [
                c
                for c in seed_listings
                if (c.external_product_id or "").strip().lower() == token.lower()
            ]
            if len(token_matches) == 1:
                matched_listing = token_matches[0]

        if matched_listing is None:
            return None

        product = db.get(Product, matched_listing.product_id)
        if product is None:
            return None

        sibling_rows = (
            db.execute(
                select(ProductListing)
                .where(ProductListing.product_id == product.id)
                .order_by(ProductListing.marketplace_code)
            )
            .scalars()
            .all()
        )
        review_rows = (
            db.execute(
                select(CustomerReview)
                .where(CustomerReview.product_id == product.id)
                .order_by(CustomerReview.is_synthetic, CustomerReview.id)
            )
            .scalars()
            .all()
        )
        price_rows = (
            db.execute(
                select(PriceSnapshot)
                .where(
                    PriceSnapshot.listing_id == matched_listing.id,
                    PriceSnapshot.is_synthetic.is_(True),
                )
                .order_by(PriceSnapshot.observed_at.asc())
            )
            .scalars()
            .all()
        )

        sourced_reviews: List[SeedReviewRecord] = []
        demo_reviews: List[SeedReviewRecord] = []
        for rev in review_rows:
            item = SeedReviewRecord(
                id=rev.id,
                marketplace=rev.marketplace_code,
                review_rating=rev.rating,
                review_title=rev.review_title,
                review_text=rev.original_text,
                review_date_label=rev.review_date_label,
                verified_purchase=rev.verified_purchase,
                sentiment=rev.sentiment,
                is_synthetic=bool(rev.is_synthetic),
                review_record_type=rev.review_record_type,
                display_label=rev.display_label or ("DEMO" if rev.is_synthetic else "Paraphrased sourced summary"),
                quoted_verbatim=bool(rev.quoted_verbatim),
                source_url=rev.source_url,
                topic_tags=list(rev.topic_tags or []),
            )
            if rev.is_synthetic:
                demo_reviews.append(item)
            else:
                sourced_reviews.append(item)

        demo_price_history = [
            SeedPricePointRecord(
                observed_at=pt.observed_at,
                price=pt.special_price if pt.special_price is not None else pt.selling_price,
                currency=pt.currency or "INR",
                is_synthetic=True,
                history_type=pt.history_type,
                display_label=pt.display_label or "Illustrative demo history",
                warning=pt.warning,
            )
            for pt in price_rows
            if (pt.special_price is not None or pt.selling_price is not None)
        ]

        specs = product.specifications if isinstance(product.specifications, dict) else {}
        key_specs = [f"{k.replace('_', ' ').title()}: {v}" for k, v in list(specs.items())[:8] if v not in (None, "", [])]

        image_info = product.image_info if isinstance(product.image_info, dict) else {}
        image_url = image_info.get("url")
        image_urls = [str(image_url)] if isinstance(image_url, str) and image_url.startswith("https://") else []

        normalized_price = None
        if matched_listing.current_price is not None and matched_listing.current_price > 0:
            normalized_price = NormalizedPrice(
                currency=matched_listing.currency or "INR",
                selling_price=matched_listing.current_price,
                mrp=matched_listing.mrp,
                discount_percentage=matched_listing.discount_percent,
            )

        in_stock: Optional[bool] = None
        if matched_listing.availability_status == "in_stock":
            in_stock = True
        elif matched_listing.availability_status == "out_of_stock":
            in_stock = False

        affiliate_url = None
        if hasattr(connector, "build_affiliate_url"):
            affiliate_url = connector.build_affiliate_url(external_id, matched_listing.canonical_url)

        review_insights = None
        if sourced_reviews:
            review_insights = analyze_user_reviews(
                reviews=[r.review_text for r in sourced_reviews],
                source_label="Paraphrased sourced feedback",
            )
            if not review_insights.pros:
                review_insights.pros = [
                    r.review_title or r.review_text
                    for r in sourced_reviews
                    if (r.sentiment or "").lower() in ("positive", "mixed")
                ][:4]
            if not review_insights.cons:
                review_insights.cons = [
                    r.review_title or r.review_text
                    for r in sourced_reviews
                    if (r.sentiment or "").lower() in ("negative", "mixed")
                ][:4]
            if not review_insights.recurring_concerns:
                review_insights.recurring_concerns = [
                    r.review_text
                    for r in sourced_reviews
                    if (r.sentiment or "").lower() in ("negative", "mixed")
                ][:3]
            review_insights.limitations = (
                "Derived strictly from paraphrased publicly sourced customer feedback. "
                "Synthetic test records are excluded from sentiment calculations."
            )

        gated_reason = (
            "Amazon content licence restricts automated analysis without written approval (AMAZON_ANALYSIS_APPROVED=false)."
            if connector.code == "amazon_in" and not self.settings.amazon_analysis_approved
            else None
        )

        # Synthetic demo_reviews and demo_price_history MUST NOT drive factual BUY/WAIT recommendations.
        recommendation = build_recommendation(
            catalog_available=True,
            catalog_detail="Sample database · Saved marketplace snapshot",
            in_stock=in_stock,
            price_summary=None,
            review_insights=review_insights,
            video_count=0,
            analysis_gated_reason=gated_reason,
            is_simulated=True,
        )

        checked_at = matched_listing.checked_at or matched_listing.retrieved_at or datetime.now(timezone.utc)
        snapshot_label = checked_at.strftime("%Y-%m-%d")

        return ProductResolveResponse(
            resolved=True,
            status_code="resolved_seed_database",
            message=(
                f"Matched exact {connector.name} product listing in BuySure sample database "
                f"(snapshot checked {snapshot_label})."
            ),
            marketplace_code=connector.code,
            marketplace_name=connector.name,
            external_product_id=matched_listing.external_product_id,
            normalized_url=normalized_url,
            is_stale=True,
            analysis_gated_reason=gated_reason,
            resolution_source="seed_database",
            data_mode="sample_database",
            is_live=False,
            listing_status="historical_marketplace_snapshot_not_live",
            product_id=product.id,
            listing_id=matched_listing.id,
            matched_url=matched_listing.canonical_url,
            product=NormalizedProduct(
                marketplace_code=connector.code,
                marketplace_name=connector.name,
                external_product_id=matched_listing.external_product_id,
                canonical_url=matched_listing.canonical_url or normalized_url,
                affiliate_url=affiliate_url or matched_listing.canonical_url,
                title=product.canonical_title,
                brand=product.brand,
                description=product.description,
                category_path=product.category_path,
                image_urls=image_urls,
                key_specs=key_specs,
                price=normalized_price,
                in_stock=in_stock,
            ),
            provenance=ProvenanceMetadata(
                data_source=DataSourceType.CACHED,
                connector_status=connector.get_status(),
                retrieved_at=checked_at,
                provider_name="BuySure Sample Database (seed_v2)",
                notes="Saved marketplace snapshot & editorial specification summary; not live marketplace data.",
            ),
            recommendation=recommendation,
            price_history=None,
            price_summary=None,
            review_insights=review_insights,
            video_insights=None,
            seed_product=SeedProductDetails(
                id=product.id,
                category=product.category_path or "product",
                brand=product.brand or "",
                model=product.model or "",
                name=product.canonical_title or "",
                variant=product.variant,
                description=product.description,
                description_type=product.description_type,
                specifications=specs,
                editorial=SeedEditorialDetails(**(product.editorial if isinstance(product.editorial, dict) else {})),
                price_segment_snapshot=(product.metadata_json or {}).get("price_segment_snapshot"),
                availability_of_data=(product.metadata_json or {}).get("availability_of_data", {}),
                source_urls=list(product.source_urls or []),
                source_records=list(product.source_records or []),
                image_info=image_info,
            ),
            seed_listing=self._to_seed_listing_schema(matched_listing),
            sibling_listings=[self._to_seed_listing_schema(row) for row in sibling_rows],
            sourced_reviews=sourced_reviews,
            demo_reviews=demo_reviews,
            demo_price_history=demo_price_history,
        )

    def _get_curated_match_response(
        self,
        db: Session,
        connector,
        normalized_url: str,
        external_id: str,
    ) -> Optional[ProductResolveResponse]:
        """Exact PID/ASIN lookup against curated_products (never fuzzy title matching)."""
        normalized_id = external_id.strip().upper()
        if connector.code == "flipkart":
            stmt = select(CuratedProduct).where(CuratedProduct.flipkart_pid == normalized_id)
        elif connector.code == "amazon_in":
            stmt = select(CuratedProduct).where(CuratedProduct.amazon_asin == normalized_id)
        else:
            return None

        curated = db.execute(stmt).scalar_one_or_none()
        if curated is None:
            return None

        specs = curated.specifications if isinstance(curated.specifications, dict) else {}
        key_specs = [str(s) for s in specs.get("key_specs", []) if s]
        title = f"{curated.brand} {curated.model} ({curated.variant})"

        affiliate_url = None
        if hasattr(connector, "build_affiliate_url"):
            affiliate_url = connector.build_affiliate_url(None, normalized_url)

        video_items = [
            VideoInsightItem(
                video_id=v.video_id,
                title=v.title,
                channel_title=v.channel,
                published_at=v.verified_at.isoformat(),
                key_points=[f"Category: {v.video_category}", f"URL: {v.url}"],
            )
            for v in curated.video_references
        ]

        gated_reason = (
            "Amazon content licence restricts automated analysis without written approval (AMAZON_ANALYSIS_APPROVED=false)."
            if connector.code == "amazon_in" and not self.settings.amazon_analysis_approved
            else None
        )

        recommendation = build_recommendation(
            catalog_available=True,
            catalog_detail=f"{curated.provenance_label} ({curated.verification_status})",
            in_stock=None,
            price_summary=None,
            video_count=len(video_items),
            analysis_gated_reason=gated_reason,
        )

        return ProductResolveResponse(
            resolved=True,
            status_code="resolved_curated",
            message=(
                f"Matched exact {connector.name} identifier '{normalized_id}' in BuySure curated catalogue "
                f"({curated.provenance_label})."
            ),
            marketplace_code=connector.code,
            marketplace_name=connector.name,
            external_product_id=normalized_id,
            normalized_url=normalized_url,
            analysis_gated_reason=gated_reason,
            product=NormalizedProduct(
                marketplace_code=connector.code,
                marketplace_name=connector.name,
                external_product_id=normalized_id,
                canonical_url=normalized_url,
                affiliate_url=affiliate_url,
                title=title,
                brand=curated.brand,
                category_path=f"{curated.category} > {curated.subcategory}",
                image_urls=list(curated.image_references or []),
                key_specs=key_specs,
                price=None,  # Never fabricate prices/availability
                in_stock=None,
            ),
            provenance=ProvenanceMetadata(
                data_source=DataSourceType.CACHED,
                connector_status=connector.get_status(),
                retrieved_at=curated.last_verified_at,
                provider_name=f"BuySure Curated Catalogue ({curated.provenance_label})",
                notes=(
                    f"Exact match on {normalized_id}; manufacturer specs verified from {', '.join(curated.source_urls or [])}. "
                    "Live price/availability requires authorized marketplace API."
                ),
            ),
            recommendation=recommendation,
            video_insights=video_items or None,
        )

    def _get_cached_response(
        self,
        db: Session,
        connector,
        normalized_url: str,
        external_id: str,
        cache_ttl_seconds: int,
    ) -> Optional[ProductResolveResponse]:
        """Return cached ProductResolveResponse if a fresh live_api listing exists within TTL."""
        listing = db.execute(
            select(ProductListing).where(
                ProductListing.marketplace_code == connector.code,
                ProductListing.external_product_id == external_id,
                ProductListing.data_source == DataSourceType.LIVE_API.value,
            )
        ).scalar_one_or_none()
        if listing is None or listing.retrieved_at is None:
            return None

        retrieved_at = listing.retrieved_at
        if retrieved_at.tzinfo is None:
            retrieved_at = retrieved_at.replace(tzinfo=timezone.utc)
        now_utc = datetime.now(timezone.utc)
        if now_utc - retrieved_at > timedelta(seconds=cache_ttl_seconds):
            return None

        snapshots = (
            db.execute(
                select(PriceSnapshot)
                .where(PriceSnapshot.listing_id == listing.id)
                .order_by(PriceSnapshot.observed_at.asc(), PriceSnapshot.id.asc())
            )
            .scalars()
            .all()
        )
        latest_snapshot = snapshots[-1] if snapshots else None

        # BS4-04: Evaluate price freshness against latest_snapshot.observed_at, not only listing.retrieved_at.
        price_is_stale = False
        if latest_snapshot is not None and latest_snapshot.observed_at is not None:
            obs_at = latest_snapshot.observed_at
            if obs_at.tzinfo is None:
                obs_at = obs_at.replace(tzinfo=timezone.utc)
            if now_utc - obs_at > timedelta(seconds=cache_ttl_seconds):
                price_is_stale = True

        meta = listing.raw_metadata if isinstance(listing.raw_metadata, dict) else {}
        price: Optional[NormalizedPrice] = None
        if latest_snapshot is not None and any(
            v is not None for v in (latest_snapshot.selling_price, latest_snapshot.special_price, latest_snapshot.mrp)
        ):
            price = NormalizedPrice(
                currency=latest_snapshot.currency,
                selling_price=latest_snapshot.selling_price,
                special_price=latest_snapshot.special_price,
                mrp=latest_snapshot.mrp,
                discount_percentage=meta.get("discount_percentage"),
            )
        elif listing.current_price is not None or listing.mrp is not None:
            price = NormalizedPrice(
                currency=listing.currency,
                selling_price=listing.current_price,
                mrp=listing.mrp,
                discount_percentage=meta.get("discount_percentage"),
            )

        image_urls = list(meta.get("image_urls", []))
        if not image_urls and listing.image_url:
            image_urls = [listing.image_url]

        # BS4-05: Always return the current caller's sanitized normalized_url (no cross-user URL leak).
        normalized_product = NormalizedProduct(
            marketplace_code=connector.code,
            marketplace_name=connector.name,
            external_product_id=listing.external_product_id,
            canonical_url=normalized_url,
            affiliate_url=meta.get("affiliate_url"),
            title=listing.title,
            brand=listing.brand,
            description=listing.description,
            category_path=listing.product.category_path if listing.product else None,
            image_urls=image_urls,
            key_specs=list(meta.get("key_specs", [])),
            offers=list(meta.get("offers", [])),
            price=price,
            in_stock=listing.in_stock,
            cod_available=meta.get("cod_available"),
        )

        price_history, price_summary = build_price_history_and_summary(
            snapshots,
            default_currency=listing.currency or connector.currency,
        )
        gated_reason = (
            None
            if not (connector.code == "amazon_in" and not self.settings.amazon_analysis_approved)
            else "Amazon content licence restricts automated analysis without written approval."
        )
        recommendation = build_recommendation(
            catalog_available=True,
            catalog_detail=connector.integration_type,
            in_stock=listing.in_stock,
            price_summary=price_summary,
            analysis_gated_reason=gated_reason,
        )

        return ProductResolveResponse(
            resolved=True,
            status_code="resolved_cached",
            message=(
                "Served cached product metadata (price observation may be stale)."
                if price_is_stale
                else "Served cached product metadata within configured freshness TTL."
            ),
            marketplace_code=connector.code,
            marketplace_name=connector.name,
            external_product_id=listing.external_product_id,
            normalized_url=normalized_url,
            is_stale=price_is_stale,
            analysis_gated_reason=gated_reason,
            product=normalized_product,
            provenance=ProvenanceMetadata(
                data_source=DataSourceType.CACHED,
                connector_status=connector.get_status(),
                retrieved_at=retrieved_at,
                provider_name=connector.integration_type,
                notes="Served from cached catalog record within configured TTL.",
            ),
            price_history=price_history,
            price_summary=price_summary,
            recommendation=recommendation,
        )

    def _persist_and_enrich(self, db: Session, response: ProductResolveResponse) -> None:
        self._persist_resolution(db, response)
        if response.resolved and response.product and response.product.external_product_id:
            listing = db.execute(
                select(ProductListing).where(
                    ProductListing.marketplace_code == response.marketplace_code,
                    ProductListing.external_product_id == response.product.external_product_id,
                )
            ).scalar_one_or_none()
            snapshots = (
                db.execute(
                    select(PriceSnapshot)
                    .where(PriceSnapshot.listing_id == listing.id)
                    .order_by(PriceSnapshot.observed_at.asc(), PriceSnapshot.id.asc())
                )
                .scalars()
                .all()
                if listing is not None
                else []
            )
            price_history, price_summary = build_price_history_and_summary(
                snapshots,
                default_currency=response.product.price.currency if response.product.price else "INR",
            )
            response.price_history = price_history
            response.price_summary = price_summary
            response.recommendation = build_recommendation(
                catalog_available=True,
                catalog_detail=response.provenance.provider_name,
                in_stock=response.product.in_stock,
                price_summary=price_summary,
                analysis_gated_reason=response.analysis_gated_reason,
            )
        else:
            self._enrich_without_db(response)

    def _enrich_without_db(self, response: ProductResolveResponse) -> None:
        if response.recommendation is None:
            response.recommendation = build_recommendation(
                catalog_available=response.resolved,
                catalog_detail=response.provenance.provider_name if response.resolved else response.status_code,
                in_stock=response.product.in_stock if response.product else None,
                price_summary=response.price_summary,
                analysis_gated_reason=response.analysis_gated_reason,
            )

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
                            "affiliate_url": normalized.affiliate_url,
                            "cod_available": normalized.cod_available,
                            "discount_percentage": (
                                normalized.price.discount_percentage if normalized.price else None
                            ),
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
                .order_by(desc(PriceSnapshot.observed_at), desc(PriceSnapshot.id))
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
        new_discount = normalized.price.discount_percentage if normalized.price else None
        listing.raw_metadata = {
            "key_specs": normalized.key_specs if normalized.key_specs else existing_meta.get("key_specs", []),
            "offers": normalized.offers if normalized.offers else existing_meta.get("offers", []),
            "image_urls": normalized.image_urls if normalized.image_urls else existing_meta.get("image_urls", []),
            "affiliate_url": normalized.affiliate_url or existing_meta.get("affiliate_url"),
            "cod_available": (
                normalized.cod_available
                if normalized.cod_available is not None
                else existing_meta.get("cod_available")
            ),
            "discount_percentage": (
                new_discount if new_discount is not None else existing_meta.get("discount_percentage")
            ),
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
