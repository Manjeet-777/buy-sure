"""Tests for Stage 2-5 real-integration features: gates, Amazon OAuth2, short-links, BS4 fixes, review & rec."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Generator

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.connectors.marketplaces.amazon_in import AmazonIndiaConnector
from app.connectors.marketplaces.flipkart import FlipkartConnector
from app.connectors.registry import MarketplaceRegistry
from app.core.config import Settings, get_settings
from app.core.security import URLValidationError, validate_product_url
from app.core.shortlink import resolve_short_link
from app.main import create_app
from app.models.base import Base, get_db
from app.models.product import PriceSnapshot, ProductListing
from app.schemas.marketplace import ConnectorStatus
from app.schemas.product import DataSourceType, NormalizedPrice, PriceSummary
from app.services.product_resolver import ProductResolverService
from app.services.recommendation_engine import build_recommendation
from app.services.review_analyzer import analyze_user_reviews


def _make_api_client(tmp_path: Path, **overrides) -> tuple[TestClient, sessionmaker]:
    db_file = tmp_path / "real_features.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)
    settings = Settings(database_url=f"sqlite:///{db_file}", **overrides)
    app = create_app(settings=settings)
    app.dependency_overrides[get_settings] = lambda: settings

    def _override_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    return TestClient(app), TestingSessionLocal


# ---------------------------------------------------------------------------
# Stage 2: Flipkart gating & affiliate link
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_flipkart_disabled_flag_blocks_outbound_calls() -> None:
    connector = FlipkartConnector(
        settings=Settings(
            flipkart_enabled=False,
            flipkart_affiliate_id="aff-1",
            flipkart_affiliate_token="tok-secret",
        )
    )
    assert connector.get_status() == ConnectorStatus.DISABLED
    validated = validate_product_url(
        "https://www.flipkart.com/item/p/itm1?pid=MOBHQV9YZGYG64U7",
        allowed_domains=connector.allowed_domains,
    )
    res = await connector.resolve_product(validated)
    assert res.resolved is False
    assert res.status_code == "connector_disabled"


def test_flipkart_affiliate_url_uses_id_only_never_token() -> None:
    connector = FlipkartConnector(
        settings=Settings(
            flipkart_enabled=True,
            flipkart_affiliate_id="myaffid",
            flipkart_affiliate_token="super-secret-token",
        )
    )
    aff_url = connector.build_affiliate_url(
        "https://www.flipkart.com/phone/p/itm1?pid=MOB12345678",
        "https://www.flipkart.com/phone/p/itm1?pid=MOB12345678",
    )
    assert aff_url is not None
    assert "affid=myaffid" in aff_url
    assert "super-secret-token" not in aff_url


# ---------------------------------------------------------------------------
# Stage 3: Amazon Creators API OAuth 2.0 & permission gates
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_amazon_creators_api_oauth_caching_and_analysis_gate() -> None:
    token_calls = 0
    catalog_calls = 0

    def _handler(req: httpx.Request) -> httpx.Response:
        nonlocal token_calls, catalog_calls
        if "api.amazon.co.uk" in req.url.host:
            token_calls += 1
            assert req.headers.get("content-type") == "application/json"
            return httpx.Response(200, json={"access_token": "tok-live-abc", "expires_in": 3600})
        if "creatorsapi.amazon" in req.url.host:
            catalog_calls += 1
            assert req.headers.get("x-marketplace") == "www.amazon.in"
            assert req.headers.get("authorization") == "Bearer tok-live-abc"
            return httpx.Response(
                200,
                json={
                    "itemsResult": {
                        "items": [
                            {
                                "asin": "B0CHX1W1XY",
                                "detailPageURL": "https://www.amazon.in/dp/B0CHX1W1XY",
                                "itemInfo": {
                                    "title": {"displayValue": "Apple iPhone 15"},
                                    "byLineInfo": {"brand": {"displayValue": "Apple"}},
                                    "features": {"displayValues": ["6.1-inch Display", "A16 Bionic"]},
                                    "classifications": {"productGroup": {"displayValue": "Wireless"}},
                                },
                                "images": {
                                    "primary": {"large": {"url": "https://m.media-amazon.com/images/I/sample.jpg"}}
                                },
                                "offersV2": {
                                    "listings": [
                                        {
                                            "price": {
                                                "money": {"amount": 65999.0, "currency": "INR"},
                                                "savingBasis": {"money": {"amount": 79900.0, "currency": "INR"}},
                                            },
                                            "availability": {"type": "IN_STOCK"},
                                        }
                                    ]
                                },
                            }
                        ]
                    }
                },
            )
        return httpx.Response(404)

    settings = Settings(
        amazon_enabled=True,
        amazon_analysis_approved=False,
        amazon_associate_tag="buysure-21",
        amazon_creators_credential_id="cid-1",
        amazon_creators_credential_secret="csec-1",
        amazon_creators_version="3.2",
    )
    connector = AmazonIndiaConnector(settings=settings)
    validated = validate_product_url("https://www.amazon.in/dp/B0CHX1W1XY", allowed_domains=connector.allowed_domains)

    async with httpx.AsyncClient(transport=httpx.MockTransport(_handler)) as client:
        r1 = await connector.resolve_product(validated, client=client)
        r2 = await connector.resolve_product(validated, client=client)

    assert token_calls == 1  # Token cached across calls!
    assert catalog_calls == 2
    assert r1.resolved is True
    assert r2.resolved is True
    assert r1.product is not None
    assert r1.product.title == "Apple iPhone 15"
    assert r1.product.price is not None
    assert r1.product.price.selling_price == Decimal("65999.00")
    assert r1.product.affiliate_url is not None
    assert "tag=buysure-21" in r1.product.affiliate_url
    assert r1.analysis_gated_reason is not None  # Analysis gated because AMAZON_ANALYSIS_APPROVED=false


@pytest.mark.asyncio
async def test_amazon_creators_api_rejects_mismatched_asin() -> None:
    def _handler(req: httpx.Request) -> httpx.Response:
        if "api.amazon.co.uk" in req.url.host:
            return httpx.Response(200, json={"access_token": "tok-1", "expires_in": 3600})
        return httpx.Response(
            200,
            json={"itemsResult": {"items": [{"asin": "B0WRONG123", "itemInfo": {"title": {"displayValue": "Wrong"}}}]}},
        )

    settings = Settings(
        amazon_enabled=True,
        amazon_associate_tag="buysure-21",
        amazon_creators_credential_id="cid-1",
        amazon_creators_credential_secret="csec-1",
        amazon_creators_version="3.2",
    )
    connector = AmazonIndiaConnector(settings=settings)
    validated = validate_product_url("https://www.amazon.in/dp/B0CHX1W1XY", allowed_domains=connector.allowed_domains)

    async with httpx.AsyncClient(transport=httpx.MockTransport(_handler)) as client:
        res = await connector.resolve_product(validated, client=client)

    assert res.resolved is False
    assert res.status_code == "invalid_upstream_response"


# ---------------------------------------------------------------------------
# Short-link SSRF safety
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_shortlink_resolver_allows_valid_marketplace_redirect_and_blocks_evil_host() -> None:
    def _good_redirect(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"location": "https://www.amazon.in/dp/B0CHX1W1XY?utm_source=x"})

    short_url = validate_product_url("https://amzn.in/d/abc123", allowed_domains=("amzn.in",))
    async with httpx.AsyncClient(transport=httpx.MockTransport(_good_redirect)) as client:
        resolved = await resolve_short_link(
            short_url,
            allowed_final_domains=("www.amazon.in", "amazon.in"),
            client=client,
        )
    assert resolved.normalized_url == "https://www.amazon.in/dp/B0CHX1W1XY"

    def _evil_redirect(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"location": "https://127.0.0.1/latest/meta-data"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(_evil_redirect)) as client:
        with pytest.raises(URLValidationError):
            await resolve_short_link(
                short_url,
                allowed_final_domains=("www.amazon.in", "amazon.in"),
                client=client,
            )


# ---------------------------------------------------------------------------
# BS4-04, BS4-05, BS4-07, BS4-11
# ---------------------------------------------------------------------------


def test_bs4_07_price_precision_quantized_to_two_decimals() -> None:
    p = NormalizedPrice(currency="INR", selling_price=Decimal("19999.996"), mrp=Decimal("25000"))
    assert p.selling_price == Decimal("20000.00")
    assert p.mrp == Decimal("25000.00")


@pytest.mark.asyncio
async def test_bs4_04_05_11_cache_privacy_freshness_and_field_consistency(tmp_path: Path) -> None:
    db_file = tmp_path / "bs4_cache.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    payload = {
        "productBaseInfoV1": {
            "productId": "MOBBS4TEST0001",
            "title": "BS4 Test Phone",
            "productUrl": "https://www.flipkart.com/bs4-phone/p/itm1?pid=MOBBS4TEST0001",
            "flipkartSellingPrice": {"amount": 19999, "currency": "INR"},
            "flipkartSpecialPrice": {"amount": 17999, "currency": "INR"},
            "maximumRetailPrice": {"amount": 22999, "currency": "INR"},
            "discountPercentage": 22,
            "inStock": True,
            "codAvailable": True,
        }
    }
    settings = Settings(
        flipkart_enabled=True,
        flipkart_affiliate_id="aff-bs4",
        flipkart_affiliate_token="tok-bs4",
        cache_ttl_seconds=300,
    )
    service = ProductResolverService(registry=MarketplaceRegistry(settings=settings), settings=settings)

    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _r: httpx.Response(200, json=payload))) as client:
        with SessionLocal() as db:
            r1 = await service.resolve("https://www.flipkart.com/first-path/p/itm1?pid=MOBBS4TEST0001", db=db, client=client)

    # Backdate snapshot observation to simulate stale price while listing.retrieved_at is still fresh
    with SessionLocal() as db:
        snap = db.execute(select(PriceSnapshot)).scalar_one()
        snap.observed_at = datetime.now(timezone.utc) - timedelta(seconds=600)
        db.commit()

    with SessionLocal() as db:
        r2 = await service.resolve("https://www.flipkart.com/second-caller/p/itm1?pid=MOBBS4TEST0001", db=db)

    assert r1.status_code == "resolved_live"
    assert r2.status_code == "resolved_cached"
    assert r2.provenance.data_source == DataSourceType.CACHED
    # BS4-04: Stale price detected even though listing.retrieved_at is recent
    assert r2.is_stale is True
    # BS4-05: Caller 2 sees their own sanitized URL, NOT caller 1's URL
    assert r2.product is not None
    assert r2.product.canonical_url == "https://www.flipkart.com/second-caller/p/itm1?pid=MOBBS4TEST0001"
    # BS4-11: cod_available, discount_percentage, special_price, and affiliate_url preserved consistently
    assert r2.product.cod_available is True
    assert r2.product.affiliate_url is not None
    assert "affid=aff-bs4" in r2.product.affiliate_url
    assert r2.product.price is not None
    assert r2.product.price.special_price == Decimal("17999.00")
    assert r2.product.price.discount_percentage == 22.0


# ---------------------------------------------------------------------------
# Stage 5: Review analysis, recommendation engine, and API gate
# ---------------------------------------------------------------------------


def test_review_analyzer_and_recommendation_engine() -> None:
    empty = analyze_user_reviews(raw_text="")
    assert empty.review_count == 0
    rec_empty = build_recommendation(catalog_available=False, review_insights=empty)
    assert rec_empty.decision == "INSUFFICIENT DATA"
    assert rec_empty.confidence is None

    pos_insights = analyze_user_reviews(
        raw_text="Great battery life and awesome display!\nFast smooth performance, worth the value."
    )
    assert pos_insights.positive_count == 2
    assert "Battery" in pos_insights.aspects
    rec_buy = build_recommendation(
        catalog_available=True,
        in_stock=True,
        price_summary=PriceSummary(
            observation_count=3,
            latest_price=Decimal("15000.00"),
            min_price=Decimal("14999.00"),
            max_price=Decimal("19999.00"),
            sufficient_history=True,
        ),
        review_insights=pos_insights,
    )
    assert rec_buy.decision == "BUY"
    assert rec_buy.confidence is None
    assert len(rec_buy.reasons) >= 2


def test_analyze_reviews_endpoint_enforces_amazon_gate(tmp_path: Path) -> None:
    client, _ = _make_api_client(tmp_path, amazon_analysis_approved=False)

    res_blocked = client.post(
        "/api/v1/products/analyze-reviews",
        json={"marketplace_code": "amazon_in", "raw_text": "Great phone!", "amazon_analysis_approved": True},
    )
    assert res_blocked.status_code == 403
    assert res_blocked.json()["detail"]["code"] == "analysis_permission_required"

    res_ok = client.post(
        "/api/v1/products/analyze-reviews",
        json={"marketplace_code": "flipkart", "raw_text": "Battery is great and screen is bright."},
    )
    assert res_ok.status_code == 200
    assert res_ok.json()["review_insights"]["review_count"] == 1
    assert res_ok.json()["recommendation"]["decision"] == "BUY"
