"""Tests for Phase 1 Review Intelligence Engine: ingestion, provenance, ABSA, traceability, migrations."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Generator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.main import create_app
from app.models.base import Base, get_db
from app.models.marketplace import MarketplaceRecord
from app.models.product import ProductListing
from app.models.review import CustomerReview, ReviewAnalysisRun, ReviewAspectFinding, ReviewTheme
from app.services.review_ingestion import detect_review_language

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _make_client(tmp_path: Path, **overrides) -> tuple[TestClient, sessionmaker]:
    db_file = tmp_path / "review_intel.db"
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


def test_language_detection_english_hindi_hinglish() -> None:
    assert detect_review_language("Battery backup is solid and display is bright.") == "en"
    assert detect_review_language("फोन की बैटरी बहुत अच्छी है और कैमरा शानदार है।") == "hi"
    assert detect_review_language("Camera achha hai lekin battery bohot jaldi drain hoti hai.") == "hinglish"


def test_ingest_reviews_preserves_missing_metadata_and_detects_duplicates(tmp_path: Path) -> None:
    client, session_factory = _make_client(tmp_path)

    with session_factory() as db:
        db.add(MarketplaceRecord(code="flipkart", name="Flipkart", connector_status="disabled", allowed_domains=["www.flipkart.com"]))
        db.flush()
        db.add(
            ProductListing(
                marketplace_code="flipkart",
                external_product_id="MOBREV0001",
                canonical_url="https://www.flipkart.com/p/itm1?pid=MOBREV0001",
                connector_status="disabled",
            )
        )
        db.commit()

    payload = {
        "marketplace_code": "flipkart",
        "external_product_id": "MOBREV0001",
        "source_type": "user_provided",
        "source_label": "User pasted",
        "reviews": [
            {"text": "Battery backup is awesome and screen is crisp."},
            {"text": "  battery backup is awesome and screen is crisp.  "},  # duplicate in batch
            {
                "text": "Camera achha hai lekin battery bohot garam hoti hai.",
                "rating": "3.0",
                "verified_purchase": True,
            },
        ],
    }

    res1 = client.post("/api/v1/products/ingest-reviews", json=payload)
    assert res1.status_code == 200
    body1 = res1.json()
    assert body1["ingested_count"] == 2
    assert body1["duplicate_count"] == 1
    assert body1["analysis_run_id"] is not None

    # Metadata must never be fabricated for review 1
    first_rev = body1["ingested_reviews"][0]
    assert first_rev["rating"] is None
    assert first_rev["review_date"] is None
    assert first_rev["verified_purchase"] is None
    assert first_rev["language"] == "en"

    second_rev = body1["ingested_reviews"][1]
    assert second_rev["language"] == "hinglish"
    assert Decimal(str(second_rev["rating"])) == Decimal("3.00")
    assert second_rev["verified_purchase"] is True

    # Traceability: aspect findings reference real ingested review IDs
    battery_finding = next(f for f in body1["aspect_findings"] if f["aspect_name"] == "Battery")
    assert set(battery_finding["supporting_review_ids"]) == {first_rev["id"], second_rev["id"]}
    assert len(battery_finding["evidence_quotes"]) == 2

    # Second call with same reviews -> deduplicated against persisted DB rows
    res2 = client.post("/api/v1/products/ingest-reviews", json=payload)
    assert res2.status_code == 200
    assert res2.json()["ingested_count"] == 0
    assert res2.json()["duplicate_count"] == 3

    with session_factory() as db:
        assert len(db.execute(select(CustomerReview)).scalars().all()) == 2
        assert len(db.execute(select(ReviewAnalysisRun)).scalars().all()) == 1
        assert len(db.execute(select(ReviewAspectFinding)).scalars().all()) >= 2
        assert len(db.execute(select(ReviewTheme)).scalars().all()) >= 1


def test_csv_ingestion_validates_fields_and_computes_rating_consistency(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path)
    csv_data = (
        "text,rating,verified_purchase,review_date\n"
        "\"Great display and super fast performance\",5,true,2026-12-01T10:00:00Z\n"
        "\"बैटरी अच्छी है और स्क्रीन भी बढ़िया है\",4,yes,2026-12-02T12:00:00Z\n"
    )
    res = client.post(
        "/api/v1/products/ingest-reviews",
        json={"csv_content": csv_data, "source_type": "user_provided", "source_label": "User CSV"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["ingested_count"] == 2
    assert body["rating_distribution"]["rated_count"] == 2
    assert Decimal(str(body["rating_distribution"]["average_rating"])) == Decimal("4.50")
    assert body["rating_distribution"]["rating_consistency"] == "consistent_positive"


@pytest.mark.parametrize(
    ("bad_payload", "expected_status"),
    [
        ({"reviews": [{"text": "ab"}]}, 422),  # too short
        ({"reviews": [{"text": "Valid review text", "rating": 6}]}, 422),  # rating > 5
        ({"csv_content": "author,rating\nAlice,5\n"}, 422),  # missing text column
        ({"csv_content": "text,rating\nValid review,invalid_num\n"}, 422),  # invalid rating in CSV
        ({"csv_content": "text,review_date\nValid review,not-a-date\n"}, 422),  # invalid date in CSV
        ({"source_label": "flipkart_affiliate_api", "raw_text": "Product title"}, 400),  # catalog != reviews
    ],
)
def test_ingest_reviews_rejects_invalid_and_non_compliant_inputs(
    tmp_path: Path, bad_payload: dict, expected_status: int
) -> None:
    client, _ = _make_client(tmp_path)
    res = client.post("/api/v1/products/ingest-reviews", json=bad_payload)
    assert res.status_code == expected_status


def test_ingest_reviews_enforces_amazon_permission_gate(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path, amazon_analysis_approved=False)
    res = client.post(
        "/api/v1/products/ingest-reviews",
        json={"marketplace_code": "amazon_in", "raw_text": "Great phone with fast charging."},
    )
    assert res.status_code == 403
    assert res.json()["detail"]["code"] == "analysis_permission_required"


def test_alembic_0002_review_intelligence_upgrade_and_downgrade(tmp_path: Path) -> None:
    db_file = tmp_path / "alembic_0002.db"
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_file}")

    command.upgrade(cfg, "head")
    engine = create_engine(f"sqlite:///{db_file}")
    tables = set(inspect(engine).get_table_names())
    assert {"customer_reviews", "review_analysis_runs", "review_aspect_findings", "review_themes"}.issubset(tables)

    command.downgrade(cfg, "0001_initial_schema")
    tables_after = set(inspect(engine).get_table_names())
    assert "customer_reviews" not in tables_after
    assert "product_listings" in tables_after
