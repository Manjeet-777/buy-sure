"""Regression tests for Backend Audit Remediation Phase 1 (C2, C3, C4, D1)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, select
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import sessionmaker
from sqlalchemy.schema import CreateTable

from app.connectors.marketplaces.flipkart import FlipkartConnector
from app.connectors.registry import MarketplaceRegistry
from app.core.config import Settings
from app.core.security import validate_product_url
from app.models.base import Base
from app.models.product import PriceSnapshot, Product, ProductListing
from app.schemas.product import (
    ConnectorStatus,
    DataSourceType,
    NormalizedPrice,
    NormalizedProduct,
    ProductResolveResponse,
    ProvenanceMetadata,
)
from app.services.product_resolver import ProductResolverService


def _make_session_factory(tmp_path: Path):
    db_file = tmp_path / "remediation_test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


# ---------------------------------------------------------------------------
# Task 1 (C2): Malformed JSON, incorrect field types, invalid prices
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "bad_payload",
    [
        [{"productId": "MOBHQV9YZGYG64U7"}],
        "unexpected-string-payload",
        {"productInfoList": "not-a-list"},
        {"productInfoList": ["not-an-object"]},
        {"productBaseInfoV1": ["not-an-object"]},
    ],
)
async def test_c2_malformed_json_structure_returns_invalid_upstream_response(bad_payload) -> None:
    transport = httpx.MockTransport(lambda _req: httpx.Response(200, json=bad_payload))
    connector = FlipkartConnector(
        settings=Settings(flipkart_enabled=True, flipkart_affiliate_id="aff-1", flipkart_affiliate_token="tok-1")
    )
    validated = validate_product_url(
        "https://www.flipkart.com/item/p/itm1?pid=MOBHQV9YZGYG64U7",
        allowed_domains=connector.allowed_domains,
    )
    async with httpx.AsyncClient(base_url="https://affiliate-api.flipkart.net", transport=transport) as client:
        res = await connector.resolve_product(validated, client=client)

    assert res.resolved is False
    assert res.status_code == "invalid_upstream_response"
    assert res.product is None


@pytest.mark.asyncio
async def test_c2_incorrect_field_types_become_null_without_crashing() -> None:
    payload = {
        "productBaseInfoV1": {
            "productId": "MOBHQV9YZGYG64U7",
            "title": 12345,  # numeric title -> None
            "productBrand": ["BrandArray"],  # invalid brand -> None
            "productDescription": {"text": "nested"},  # invalid description -> None
            "flipkartSellingPrice": 19999,  # non-dict price object -> ignored
            "maximumRetailPrice": {"amount": "24999.00", "currency": "INR"},
            "inStock": "yes-maybe",  # invalid bool -> None
            "codAvailable": 99,  # invalid bool -> None
            "offers": [123, None, "10% Instant Discount"],
        },
        "categorySpecificInfoV1": {
            "keySpecs": [None, 42, "8 GB RAM"],
        },
    }
    transport = httpx.MockTransport(lambda _req: httpx.Response(200, json=payload))
    connector = FlipkartConnector(
        settings=Settings(flipkart_enabled=True, flipkart_affiliate_id="aff-1", flipkart_affiliate_token="tok-1")
    )
    validated = validate_product_url(
        "https://www.flipkart.com/item/p/itm1?pid=MOBHQV9YZGYG64U7",
        allowed_domains=connector.allowed_domains,
    )
    async with httpx.AsyncClient(base_url="https://affiliate-api.flipkart.net", transport=transport) as client:
        res = await connector.resolve_product(validated, client=client)

    assert res.resolved is True
    assert res.product is not None
    assert res.product.title is None
    assert res.product.brand is None
    assert res.product.description is None
    assert res.product.in_stock is None
    assert res.product.cod_available is None
    assert res.product.price is not None
    assert res.product.price.selling_price is None
    assert res.product.price.mrp == Decimal("24999.00")
    assert res.product.offers == ["10% Instant Discount"]
    assert res.product.key_specs == ["8 GB RAM"]


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_amount", ["NaN", "Infinity", "-Infinity", -500, 0, "1e20", True])
async def test_c2_invalid_prices_are_rejected_and_not_persisted(bad_amount) -> None:
    payload = {
        "productBaseInfoV1": {
            "productId": "MOBHQV9YZGYG64U7",
            "title": "Valid Title",
            "flipkartSellingPrice": {"amount": bad_amount, "currency": "INR"},
            "discountPercentage": -15,
        }
    }
    transport = httpx.MockTransport(lambda _req: httpx.Response(200, json=payload))
    connector = FlipkartConnector(
        settings=Settings(flipkart_enabled=True, flipkart_affiliate_id="aff-1", flipkart_affiliate_token="tok-1")
    )
    validated = validate_product_url(
        "https://www.flipkart.com/item/p/itm1?pid=MOBHQV9YZGYG64U7",
        allowed_domains=connector.allowed_domains,
    )
    async with httpx.AsyncClient(base_url="https://affiliate-api.flipkart.net", transport=transport) as client:
        res = await connector.resolve_product(validated, client=client)

    assert res.resolved is True
    assert res.product is not None
    assert res.product.price is None


@pytest.mark.parametrize("bad_decimal", [Decimal("NaN"), Decimal("Infinity"), Decimal("-1"), Decimal("0")])
def test_c2_normalized_price_schema_rejects_invalid_values(bad_decimal: Decimal) -> None:
    with pytest.raises(ValidationError):
        NormalizedPrice(currency="INR", selling_price=bad_decimal)


# ---------------------------------------------------------------------------
# Task 2 (C3): Protect existing product data & prevent empty/duplicate snapshots
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_c3_partial_response_preserves_existing_data_and_prevents_empty_snapshots(tmp_path: Path) -> None:
    session_factory = _make_session_factory(tmp_path)
    settings = Settings(flipkart_enabled=True, flipkart_affiliate_id="aff-1", flipkart_affiliate_token="tok-1", cache_ttl_seconds=0)
    service = ProductResolverService(registry=MarketplaceRegistry(settings=settings), settings=settings)

    full_payload = {
        "productBaseInfoV1": {
            "productId": "MOBPRESERVE0001",
            "title": "Full Phone Title",
            "productBrand": "PhoneBrand",
            "productDescription": "Detailed original description.",
            "imageUrls": {"400x400": "https://img.fkcdn.com/full.jpg"},
            "flipkartSellingPrice": {"amount": 20000, "currency": "INR"},
            "maximumRetailPrice": {"amount": 25000, "currency": "INR"},
            "inStock": True,
            "offers": ["Bank Offer"],
        },
        "categorySpecificInfoV1": {"keySpecs": ["128 GB ROM"]},
    }
    partial_payload = {
        "productBaseInfoV1": {
            "productId": "MOBPRESERVE0001",
            "title": None,
            "productBrand": None,
            "productDescription": None,
            # No price, no image, no specs, no inStock
        }
    }

    url = "https://www.flipkart.com/phone/p/itm1?pid=MOBPRESERVE0001"
    with session_factory() as db:
        t1 = httpx.MockTransport(lambda _req: httpx.Response(200, json=full_payload))
        async with httpx.AsyncClient(base_url="https://affiliate-api.flipkart.net", transport=t1) as c1:
            await service.resolve(url, db=db, client=c1)

        t2 = httpx.MockTransport(lambda _req: httpx.Response(200, json=partial_payload))
        async with httpx.AsyncClient(base_url="https://affiliate-api.flipkart.net", transport=t2) as c2:
            await service.resolve(url, db=db, client=c2)

    with session_factory() as db:
        listing = db.execute(select(ProductListing)).scalar_one()
        snapshots = db.execute(select(PriceSnapshot)).scalars().all()
        assert listing.title == "Full Phone Title"
        assert listing.brand == "PhoneBrand"
        assert listing.description == "Detailed original description."
        assert listing.image_url == "https://img.fkcdn.com/full.jpg"
        assert listing.current_price == Decimal("20000.00")
        assert listing.mrp == Decimal("25000.00")
        assert listing.in_stock is True
        assert listing.raw_metadata["key_specs"] == ["128 GB ROM"]
        assert listing.raw_metadata["offers"] == ["Bank Offer"]
        # Partial response with no price must NOT create an empty snapshot
        assert len(snapshots) == 1


@pytest.mark.asyncio
async def test_c3_duplicate_price_snapshot_prevented_and_history_preserved(tmp_path: Path) -> None:
    session_factory = _make_session_factory(tmp_path)
    settings = Settings(flipkart_enabled=True, flipkart_affiliate_id="aff-1", flipkart_affiliate_token="tok-1", cache_ttl_seconds=0)
    service = ProductResolverService(registry=MarketplaceRegistry(settings=settings), settings=settings)

    payload_20k = {
        "productBaseInfoV1": {
            "productId": "MOBHIST00000001",
            "title": "History Phone",
            "flipkartSellingPrice": {"amount": 20000, "currency": "INR"},
            "inStock": True,
        }
    }
    payload_18k = {
        "productBaseInfoV1": {
            "productId": "MOBHIST00000001",
            "title": "History Phone",
            "flipkartSellingPrice": {"amount": 18000, "currency": "INR"},
            "inStock": True,
        }
    }

    url = "https://www.flipkart.com/phone/p/itm1?pid=MOBHIST00000001"
    with session_factory() as db:
        t1 = httpx.MockTransport(lambda _req: httpx.Response(200, json=payload_20k))
        async with httpx.AsyncClient(base_url="https://affiliate-api.flipkart.net", transport=t1) as c1:
            await service.resolve(url, db=db, client=c1)
            # Identical observation again -> should not duplicate snapshot
            await service.resolve(url, db=db, client=c1)

        t2 = httpx.MockTransport(lambda _req: httpx.Response(200, json=payload_18k))
        async with httpx.AsyncClient(base_url="https://affiliate-api.flipkart.net", transport=t2) as c2:
            await service.resolve(url, db=db, client=c2)

    with session_factory() as db:
        snapshots = (
            db.execute(select(PriceSnapshot).order_by(PriceSnapshot.observed_at.asc())).scalars().all()
        )
        assert len(snapshots) == 2
        assert snapshots[0].selling_price == Decimal("20000.00")
        assert snapshots[1].selling_price == Decimal("18000.00")


# ---------------------------------------------------------------------------
# Task 3 (C4): Upstream product ID verification
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_c4_product_id_mismatch_is_rejected_and_not_persisted(tmp_path: Path) -> None:
    session_factory = _make_session_factory(tmp_path)
    settings = Settings(flipkart_enabled=True, flipkart_affiliate_id="aff-1", flipkart_affiliate_token="tok-1")
    service = ProductResolverService(registry=MarketplaceRegistry(settings=settings))

    mismatched_payload = {
        "productBaseInfoV1": {
            "productId": "MOBWRONGID99999",
            "title": "Wrong Product",
            "flipkartSellingPrice": {"amount": 9999, "currency": "INR"},
        }
    }
    transport = httpx.MockTransport(lambda _req: httpx.Response(200, json=mismatched_payload))
    async with httpx.AsyncClient(base_url="https://affiliate-api.flipkart.net", transport=transport) as client:
        with session_factory() as db:
            res = await service.resolve(
                "https://www.flipkart.com/phone/p/itm1?pid=MOBREQUESTED001",
                db=db,
                client=client,
            )

    assert res.resolved is False
    assert res.status_code == "invalid_upstream_response"
    assert res.product is None
    assert "MOBWRONGID99999" in res.message

    with session_factory() as db:
        assert db.execute(select(ProductListing)).scalars().all() == []
        assert db.execute(select(PriceSnapshot)).scalars().all() == []


# ---------------------------------------------------------------------------
# Task 4 (D1): Large strings, large prices, PostgreSQL DDL compatibility
# ---------------------------------------------------------------------------


def test_d1_large_title_description_and_price_persisted_without_truncation(tmp_path: Path) -> None:
    session_factory = _make_session_factory(tmp_path)
    service = ProductResolverService(registry=MarketplaceRegistry(settings=Settings()))

    long_title = "T" * 1500
    long_description = "D" * 12000
    long_category = "Electronics > " * 80
    large_price = Decimal("999999999999.99")

    response = ProductResolveResponse(
        resolved=True,
        status_code="resolved_live",
        message="Resolved",
        marketplace_code="flipkart",
        marketplace_name="Flipkart",
        external_product_id="MOBLARGE000001",
        normalized_url="https://www.flipkart.com/item/p/itm1?pid=MOBLARGE000001",
        product=NormalizedProduct(
            marketplace_code="flipkart",
            marketplace_name="Flipkart",
            external_product_id="MOBLARGE000001",
            canonical_url="https://www.flipkart.com/item/p/itm1?pid=MOBLARGE000001",
            title=long_title,
            brand="B" * 300,
            description=long_description,
            category_path=long_category,
            price=NormalizedPrice(currency="INR", selling_price=large_price, mrp=large_price),
        ),
        provenance=ProvenanceMetadata(
            data_source=DataSourceType.LIVE_API,
            connector_status=ConnectorStatus.LIVE,
            retrieved_at=datetime.now(timezone.utc),
            provider_name="Flipkart Affiliate API v1.0",
        ),
    )

    with session_factory() as db:
        service._persist_resolution(db, response)

    with session_factory() as db:
        product = db.execute(select(Product)).scalar_one()
        listing = db.execute(select(ProductListing)).scalar_one()
        snapshot = db.execute(select(PriceSnapshot)).scalar_one()
        assert product.canonical_title == long_title
        assert product.category_path == long_category
        assert listing.title == long_title
        assert listing.description == long_description
        assert listing.current_price == large_price
        assert snapshot.selling_price == large_price


def test_d1_postgresql_ddl_compilation_uses_text_jsonb_and_numeric_16_2() -> None:
    """Verify PostgreSQL DDL compiles cleanly with TEXT, JSONB, and NUMERIC(16, 2) (no live PG server required)."""
    pg_dialect = postgresql.dialect()
    listing_ddl = str(CreateTable(ProductListing.__table__).compile(dialect=pg_dialect))
    snapshot_ddl = str(CreateTable(PriceSnapshot.__table__).compile(dialect=pg_dialect))
    product_ddl = str(CreateTable(Product.__table__).compile(dialect=pg_dialect))

    assert "title TEXT" in listing_ddl
    assert "description TEXT" in listing_ddl
    assert "canonical_url TEXT" in listing_ddl
    assert "image_url TEXT" in listing_ddl
    assert "NUMERIC(16, 2)" in listing_ddl
    assert "JSONB" in listing_ddl
    assert "NUMERIC(16, 2)" in snapshot_ddl
    assert "canonical_title TEXT" in product_ddl
    assert "category_path TEXT" in product_ddl
