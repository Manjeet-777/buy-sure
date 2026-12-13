"""Dedicated PostgreSQL integration tests (skipped unless BUYSURE_TEST_POSTGRES_URL is reachable)."""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import sessionmaker

from app.connectors.registry import MarketplaceRegistry
from app.core.config import Settings
from app.models.product import PriceSnapshot, Product, ProductListing
from app.schemas.marketplace import ConnectorStatus
from app.schemas.product import (
    DataSourceType,
    NormalizedPrice,
    NormalizedProduct,
    ProductResolveResponse,
    ProvenanceMetadata,
)
from app.services.product_resolver import ProductResolverService

BACKEND_DIR = Path(__file__).resolve().parents[1]
PG_TEST_URL = os.getenv("BUYSURE_TEST_POSTGRES_URL", "").strip()


def _get_pg_engine():
    if not PG_TEST_URL or not PG_TEST_URL.startswith("postgresql"):
        pytest.skip("BUYSURE_TEST_POSTGRES_URL is not configured; skipping live PostgreSQL tests.")
    engine = create_engine(PG_TEST_URL, pool_pre_ping=True)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except OperationalError as exc:
        pytest.skip(f"PostgreSQL instance unavailable ({exc}); skipping live PostgreSQL tests.")
    return engine


def _pg_alembic_cfg() -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", PG_TEST_URL)
    return cfg


def test_postgres_alembic_migrations_and_schema() -> None:
    engine = _get_pg_engine()
    cfg = _pg_alembic_cfg()
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")

    with engine.connect() as conn:
        cols = conn.execute(
            text(
                "SELECT column_name, data_type, numeric_precision, numeric_scale "
                "FROM information_schema.columns WHERE table_name = 'product_listings'"
            )
        ).fetchall()
        col_map = {row[0]: row for row in cols}
        assert col_map["title"][1] == "text"
        assert col_map["raw_metadata"][1] == "jsonb"
        assert (col_map["current_price"][2], col_map["current_price"][3]) == (16, 2)


def test_postgres_foreign_keys_numeric_jsonb_and_concurrency() -> None:
    engine = _get_pg_engine()
    cfg = _pg_alembic_cfg()
    command.upgrade(cfg, "head")
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    service = ProductResolverService(registry=MarketplaceRegistry(settings=Settings()))

    pid = "MOBPGCONCUR001"
    large_price = Decimal("999999999999.99")

    def _worker(idx: int) -> None:
        resp = ProductResolveResponse(
            resolved=True,
            status_code="resolved_live",
            message="Resolved",
            marketplace_code="flipkart",
            marketplace_name="Flipkart",
            external_product_id=pid,
            normalized_url=f"https://www.flipkart.com/item/p/itm1?pid={pid}",
            product=NormalizedProduct(
                marketplace_code="flipkart",
                marketplace_name="Flipkart",
                external_product_id=pid,
                canonical_url=f"https://www.flipkart.com/item/p/itm1?pid={pid}",
                title="T" * 1500,
                brand="PGBrand",
                description="D" * 5000,
                key_specs=[f"Spec-{idx}"],
                price=NormalizedPrice(currency="INR", selling_price=large_price, mrp=large_price),
                in_stock=True,
            ),
            provenance=ProvenanceMetadata(
                data_source=DataSourceType.LIVE_API,
                connector_status=ConnectorStatus.LIVE,
                retrieved_at=datetime.now(timezone.utc),
                provider_name="Flipkart Affiliate API v1.0",
            ),
        )
        with SessionLocal() as db:
            service._persist_resolution(db, resp)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(_worker, range(4)))

    with SessionLocal() as db:
        listings = db.execute(select(ProductListing).where(ProductListing.external_product_id == pid)).scalars().all()
        assert len(listings) == 1
        assert listings[0].current_price == large_price
        assert len(listings[0].title or "") == 1500
        snapshots = db.execute(select(PriceSnapshot).where(PriceSnapshot.listing_id == listings[0].id)).scalars().all()
        assert len(snapshots) == 1

        # Verify FK RESTRICT on unknown marketplace
        db.add(
            ProductListing(
                marketplace_code="unknown_pg_mp",
                external_product_id="X1",
                canonical_url="https://example.com/x",
                connector_status="unavailable",
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
