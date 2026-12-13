"""Tests for Alembic migrations (D2), concurrency (D3), and relationship integrity (D4/D5)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.connectors.registry import MarketplaceRegistry
from app.core.config import Settings
from app.models.base import Base
from app.models.marketplace import MarketplaceRecord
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


def _alembic_config(db_url: str) -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def _sqlite_fk_engine(db_url: str):
    engine = create_engine(db_url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_connection, _record):
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    return engine


def _sample_response(
    pid: str = "MOBCONCUR00001",
    price: Decimal = Decimal("19999.00"),
    title: str = "Concurrent Phone",
) -> ProductResolveResponse:
    return ProductResolveResponse(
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
            title=title,
            brand="TestBrand",
            description="Test description",
            price=NormalizedPrice(currency="INR", selling_price=price, mrp=price),
            in_stock=True,
        ),
        provenance=ProvenanceMetadata(
            data_source=DataSourceType.LIVE_API,
            connector_status=ConnectorStatus.LIVE,
            retrieved_at=datetime.now(timezone.utc),
            provider_name="Flipkart Affiliate API v1.0",
        ),
    )


# ---------------------------------------------------------------------------
# D2: Alembic upgrade / downgrade & non-destructive legacy upgrade
# ---------------------------------------------------------------------------


def test_d2_alembic_upgrade_and_downgrade_sqlite(tmp_path: Path) -> None:
    db_file = tmp_path / "alembic_cycle.db"
    db_url = f"sqlite:///{db_file}"
    cfg = _alembic_config(db_url)

    command.upgrade(cfg, "head")
    engine = _sqlite_fk_engine(db_url)
    insp = inspect(engine)
    assert {"marketplaces", "products", "product_listings", "price_snapshots", "resolution_logs"}.issubset(
        set(insp.get_table_names())
    )
    listing_indexes = {idx["name"] for idx in insp.get_indexes("product_listings")}
    assert "ix_product_listings_product_id" in listing_indexes
    assert "ix_product_listings_external_product_id" in listing_indexes
    assert "ix_product_listings_marketplace_code" not in listing_indexes

    snapshot_indexes = {idx["name"] for idx in insp.get_indexes("price_snapshots")}
    assert "ix_price_snapshots_listing_observed" in snapshot_indexes
    assert "ix_price_snapshots_listing_id" not in snapshot_indexes

    command.downgrade(cfg, "base")
    insp_after = inspect(engine)
    remaining = set(insp_after.get_table_names()) - {"alembic_version"}
    assert remaining == set()


def test_d2_alembic_upgrades_existing_legacy_db_without_losing_data(tmp_path: Path) -> None:
    db_file = tmp_path / "legacy_pre_alembic.db"
    db_url = f"sqlite:///{db_file}"
    engine = _sqlite_fk_engine(db_url)

    # Simulate an older pre-Alembic schema with narrower VARCHAR/NUMERIC columns and existing rows
    with engine.begin() as conn:
        conn.execute(text(
            "CREATE TABLE marketplaces (code VARCHAR(48) PRIMARY KEY, name VARCHAR(120) NOT NULL, "
            "country_code VARCHAR(8) NOT NULL, currency VARCHAR(8) NOT NULL, connector_status VARCHAR(32) NOT NULL, "
            "allowed_domains JSON NOT NULL, updated_at DATETIME NOT NULL)"
        ))
        conn.execute(text(
            "CREATE TABLE products (id VARCHAR(36) PRIMARY KEY, canonical_title VARCHAR(512), "
            "brand VARCHAR(160), category_path VARCHAR(512), created_at DATETIME NOT NULL, updated_at DATETIME NOT NULL)"
        ))
        conn.execute(text(
            "CREATE TABLE product_listings (id VARCHAR(36) PRIMARY KEY, product_id VARCHAR(36), "
            "marketplace_code VARCHAR(48) NOT NULL, external_product_id VARCHAR(128) NOT NULL, "
            "canonical_url VARCHAR(2048) NOT NULL, title VARCHAR(512), brand VARCHAR(160), description TEXT, "
            "image_url VARCHAR(2048), currency VARCHAR(8) NOT NULL, current_price NUMERIC(12,2), mrp NUMERIC(12,2), "
            "in_stock BOOLEAN, data_source VARCHAR(32) NOT NULL, connector_status VARCHAR(32) NOT NULL, "
            "raw_metadata JSON NOT NULL, retrieved_at DATETIME NOT NULL, created_at DATETIME NOT NULL, updated_at DATETIME NOT NULL)"
        ))
        conn.execute(text(
            "CREATE TABLE price_snapshots (id VARCHAR(36) PRIMARY KEY, listing_id VARCHAR(36) NOT NULL, "
            "currency VARCHAR(8) NOT NULL, selling_price NUMERIC(12,2), special_price NUMERIC(12,2), "
            "mrp NUMERIC(12,2), in_stock BOOLEAN, data_source VARCHAR(32) NOT NULL, observed_at DATETIME NOT NULL)"
        ))
        conn.execute(text(
            "CREATE TABLE resolution_logs (id VARCHAR(36) PRIMARY KEY, submitted_url VARCHAR(2048) NOT NULL, "
            "marketplace_code VARCHAR(48), external_product_id VARCHAR(128), connector_status VARCHAR(32) NOT NULL, "
            "data_source VARCHAR(32) NOT NULL, message VARCHAR(512) NOT NULL, created_at DATETIME NOT NULL)"
        ))
        conn.execute(text(
            "INSERT INTO marketplaces VALUES ('flipkart', 'Flipkart', 'IN', 'INR', 'live', '[\"www.flipkart.com\"]', '2026-12-01 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO products VALUES ('prod-1', 'Existing Product', 'BrandA', 'Mobiles', '2026-12-01 00:00:00', '2026-12-01 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO product_listings VALUES ('list-1', 'prod-1', 'flipkart', 'MOBLEGACY001', "
            "'https://www.flipkart.com/p/itm1?pid=MOBLEGACY001', 'Existing Product', 'BrandA', 'Old desc', NULL, "
            "'INR', 15000.00, 18000.00, 1, 'live_api', 'live', '{}', '2026-12-01 00:00:00', '2026-12-01 00:00:00', '2026-12-01 00:00:00')"
        ))
        conn.execute(text(
            "INSERT INTO price_snapshots VALUES ('snap-1', 'list-1', 'INR', 15000.00, NULL, 18000.00, 1, 'live_api', '2026-12-01 00:00:00')"
        ))

    cfg = _alembic_config(db_url)
    command.upgrade(cfg, "head")

    with engine.connect() as conn:
        listing_row = conn.execute(text("SELECT title, current_price FROM product_listings WHERE id = 'list-1'")).one()
        snap_row = conn.execute(text("SELECT selling_price FROM price_snapshots WHERE id = 'snap-1'")).one()
        assert listing_row[0] == "Existing Product"
        assert float(listing_row[1]) == 15000.0
        assert float(snap_row[0]) == 15000.0


# ---------------------------------------------------------------------------
# D4 & D5: Relationship integrity, cascades, and FK constraints
# ---------------------------------------------------------------------------


def test_d4_deleting_product_preserves_listing_and_price_history(tmp_path: Path) -> None:
    db_url = f"sqlite:///{tmp_path / 'fk_integrity.db'}"
    engine = _sqlite_fk_engine(db_url)
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    service = ProductResolverService(registry=MarketplaceRegistry(settings=Settings()))
    with SessionLocal() as db:
        service._persist_resolution(db, _sample_response(pid="MOBKEEP00001"))

    with SessionLocal() as db:
        product = db.execute(select(Product)).scalar_one()
        db.delete(product)
        db.commit()

    with SessionLocal() as db:
        assert db.execute(select(Product)).scalars().all() == []
        listing = db.execute(select(ProductListing)).scalar_one()
        snapshots = db.execute(select(PriceSnapshot)).scalars().all()
        assert listing.product_id is None
        assert len(snapshots) == 1


def test_d5_foreign_key_blocks_orphan_marketplace_listing(tmp_path: Path) -> None:
    db_url = f"sqlite:///{tmp_path / 'fk_restrict.db'}"
    engine = _sqlite_fk_engine(db_url)
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    with SessionLocal() as db:
        db.add(
            ProductListing(
                marketplace_code="nonexistent_mp",
                external_product_id="ID123",
                canonical_url="https://example.com/item",
                connector_status="unavailable",
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


# ---------------------------------------------------------------------------
# D3: Concurrency-safe upsert regression test
# ---------------------------------------------------------------------------


def test_d3_concurrent_first_time_insert_conflict_recovers_cleanly(tmp_path: Path) -> None:
    db_url = f"sqlite:///{tmp_path / 'concurrency.db'}"
    engine = _sqlite_fk_engine(db_url)
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    service = ProductResolverService(registry=MarketplaceRegistry(settings=Settings()))
    resp_first = _sample_response(pid="MOBRACE00001", price=Decimal("19999.00"))
    resp_second = _sample_response(pid="MOBRACE00001", price=Decimal("19999.00"))

    # Pre-seed marketplace and simulate another session inserting the listing right after SELECT returns None
    with SessionLocal() as db:
        service._ensure_marketplace_record(db, "flipkart", "Flipkart")
        db.commit()

    original_apply = service._apply_listing_update
    race_triggered = False

    with SessionLocal() as db:
        real_execute = db.execute

        def racing_execute(stmt, *args, **kwargs):
            nonlocal race_triggered
            res = real_execute(stmt, *args, **kwargs)
            # On the first ProductListing SELECT, simulate a concurrent transaction committing the same listing
            if not race_triggered and "product_listings" in str(stmt):
                race_triggered = True
                with SessionLocal() as other_db:
                    service._persist_resolution(other_db, resp_first)
            return res

        with patch.object(db, "execute", side_effect=racing_execute):
            with patch.object(service, "_apply_listing_update", wraps=original_apply) as apply_spy:
                service._persist_resolution(db, resp_second)
                assert apply_spy.call_count == 1

    with SessionLocal() as db:
        listings = db.execute(select(ProductListing)).scalars().all()
        snapshots = db.execute(select(PriceSnapshot)).scalars().all()
        assert len(listings) == 1
        assert listings[0].external_product_id == "MOBRACE00001"
        assert len(snapshots) == 1
