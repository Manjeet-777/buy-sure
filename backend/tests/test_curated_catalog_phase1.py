"""Tests for Phase 1 Curated Product Catalogue, Seeding, Exact PID/ASIN Matching, and Migrations."""

from __future__ import annotations

from pathlib import Path
from typing import Generator

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.main import create_app
from app.models.base import Base, get_db
from app.models.catalog import CuratedProduct
from app.seed.loader import load_seed_entries, seed_curated_catalog

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _make_client(tmp_path: Path, **overrides) -> tuple[TestClient, sessionmaker]:
    db_file = tmp_path / "catalog_phase1.db"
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


def test_seed_file_has_12_curated_products_across_3_categories() -> None:
    entries = load_seed_entries()
    assert len(entries) == 12
    by_cat: dict[str, int] = {}
    for entry in entries:
        cat = entry["category"]
        by_cat[cat] = by_cat.get(cat, 0) + 1
        assert entry["manufacturer_url"].startswith("https://")
        assert len(entry["source_urls"]) >= 1
        assert entry["provenance_label"] == "VERIFIED_PRODUCT_INFORMATION"
    assert by_cat == {"Smartphones": 4, "Monitors": 4, "Headphones": 4}


def test_seeder_is_idempotent_and_catalog_endpoints_work(tmp_path: Path) -> None:
    client, session_factory = _make_client(tmp_path)

    with session_factory() as db:
        first_count = seed_curated_catalog(db)
        second_count = seed_curated_catalog(db)
    assert first_count == 12
    assert second_count == 12

    res_all = client.get("/api/v1/catalog")
    assert res_all.status_code == 200
    assert res_all.json()["total"] == 12

    res_monitors = client.get("/api/v1/catalog?category=Monitors")
    assert res_monitors.status_code == 200
    assert res_monitors.json()["total"] == 4

    res_one = client.get("/api/v1/catalog/sony-wh-1000xm5")
    assert res_one.status_code == 200
    assert res_one.json()["brand"] == "Sony"

    res_missing = client.get("/api/v1/catalog/nonexistent-id")
    assert res_missing.status_code == 404


def test_exact_flipkart_pid_matching_and_no_fuzzy_variant_mismatch(tmp_path: Path) -> None:
    client, session_factory = _make_client(tmp_path, flipkart_enabled=False)

    with session_factory() as db:
        seed_curated_catalog(db)
        item = db.get(CuratedProduct, "oneplus-13r-12gb-256gb")
        assert item is not None
        item.flipkart_pid = "MOBVERIFIED1234"
        db.commit()

    # Exact PID match -> resolves from curated catalogue without fabricated price
    res_match = client.post(
        "/api/v1/products/resolve",
        json={"url": "https://www.flipkart.com/oneplus-13r-256gb/p/itm1?pid=MOBVERIFIED1234"},
    )
    assert res_match.status_code == 200
    body = res_match.json()
    assert body["resolved"] is True
    assert body["status_code"] == "resolved_curated"
    assert body["external_product_id"] == "MOBVERIFIED1234"
    assert "OnePlus 13R" in body["product"]["title"]
    assert body["product"]["price"] is None  # Never fabricated
    assert body["product"]["in_stock"] is None

    # Different variant PID (even with same title slug!) must NOT match the 256GB entry
    res_other_variant = client.post(
        "/api/v1/products/resolve",
        json={"url": "https://www.flipkart.com/oneplus-13r-256gb/p/itm1?pid=MOBOTHER512GB99"},
    )
    assert res_other_variant.status_code == 200
    other_body = res_other_variant.json()
    assert other_body["resolved"] is False
    assert other_body["status_code"] == "credentials_required"


def test_exact_amazon_asin_matching_preserves_analysis_gate(tmp_path: Path) -> None:
    client, session_factory = _make_client(tmp_path, amazon_enabled=False, amazon_analysis_approved=False)

    with session_factory() as db:
        seed_curated_catalog(db)
        item = db.get(CuratedProduct, "sony-wh-1000xm5")
        assert item is not None
        item.amazon_asin = "B09XS7JWHH"
        db.commit()

    res = client.post(
        "/api/v1/products/resolve",
        json={"url": "https://www.amazon.in/dp/B09XS7JWHH"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["resolved"] is True
    assert body["status_code"] == "resolved_curated"
    assert body["analysis_gated_reason"] is not None
    assert body["recommendation"]["decision"] == "INSUFFICIENT DATA"


def test_alembic_0003_curated_catalog_upgrade_and_downgrade(tmp_path: Path) -> None:
    db_file = tmp_path / "alembic_0003.db"
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_file}")

    command.upgrade(cfg, "head")
    engine = create_engine(f"sqlite:///{db_file}")
    tables = set(inspect(engine).get_table_names())
    assert {"curated_products", "curated_video_references"}.issubset(tables)

    command.downgrade(cfg, "0002_review_intelligence_schema")
    tables_after = set(inspect(engine).get_table_names())
    assert "curated_products" not in tables_after
    assert "customer_reviews" in tables_after
