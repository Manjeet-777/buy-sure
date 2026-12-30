"""Comprehensive Phase 3 tests: Quality Scoring, Smart Comparison, Preference Recommendations, Alternatives."""

from __future__ import annotations

from pathlib import Path
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.main import create_app
from app.models.base import Base, get_db
from app.models.catalog import CuratedProduct
from app.seed.loader import load_seed_entries, seed_curated_catalog
from app.services.intelligence_scoring import score_curated_product


def _make_client(tmp_path: Path, **overrides) -> tuple[TestClient, sessionmaker]:
    db_file = tmp_path / "phase3_intel.db"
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


def test_all_12_products_score_deterministically_with_simulated_safeguard(tmp_path: Path) -> None:
    client, session_factory = _make_client(tmp_path)
    with session_factory() as db:
        seed_curated_catalog(db)

    for entry in load_seed_entries():
        pid = entry["id"]
        r1 = client.get(f"/api/v1/catalog/{pid}/score")
        r2 = client.get(f"/api/v1/catalog/{pid}/score")
        assert r1.status_code == 200
        b1, b2 = r1.json(), r2.json()
        assert b1["overall_quality_score"] == b2["overall_quality_score"]
        assert b1["evidence_confidence"] == b2["evidence_confidence"]
        assert b1["is_simulated"] is True
        assert b1["data_source_label"] == "SIMULATED_TEST_REVIEWS"
        assert b1["confidence_calibrated"] is False
        assert 0.0 <= b1["overall_quality_score"] <= 100.0
        assert 0.0 < b1["evidence_confidence"] <= 0.45

        # Safeguard: small simulated sample never triggers strong BUY
        intel = client.get(f"/api/v1/catalog/{pid}/intelligence").json()
        assert intel["recommendation"]["decision"] != "BUY"


def test_missing_review_evidence_returns_null_score(tmp_path: Path) -> None:
    _, session_factory = _make_client(tmp_path)
    with session_factory() as db:
        seed_curated_catalog(db)
        prod = db.get(CuratedProduct, "oneplus-13r-12gb-256gb")
        assert prod is not None
        res = score_curated_product(
            prod,
            override_reviews=[],
            source_type="user_provided",
            data_source_label="USER_PROVIDED_REVIEWS",
        )
    assert res.overall_quality_score is None
    assert res.evidence_confidence == 0.0
    assert res.is_simulated is False
    assert "Insufficient evidence" in res.score_breakdown.formula_summary


def test_compare_two_and_three_products_and_reject_category_mismatch(tmp_path: Path) -> None:
    client, session_factory = _make_client(tmp_path)
    with session_factory() as db:
        seed_curated_catalog(db)

    # 2-product comparison (Monitors)
    r2 = client.post(
        "/api/v1/products/compare",
        json={"product_ids": ["lg-ultragear-27gn800-b-27", "acer-nitro-vg271u-m3-27"]},
    )
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["category"] == "Monitors"
    assert len(b2["products"]) == 2
    assert len(b2["aspect_comparison"]) >= 5

    # 3-product comparison (Headphones)
    r3 = client.post(
        "/api/v1/products/compare",
        json={"product_ids": ["sony-wh-1000xm5", "sennheiser-accentum-wireless", "boat-rockerz-450"]},
    )
    assert r3.status_code == 200
    b3 = r3.json()
    assert len(b3["products"]) == 3
    assert b3["best_overall_product_id"] in ("sony-wh-1000xm5", "sennheiser-accentum-wireless")

    # Cross-category mismatch rejected
    r_mismatch = client.post(
        "/api/v1/products/compare",
        json={"product_ids": ["oneplus-13r-12gb-256gb", "sony-wh-1000xm5"]},
    )
    assert r_mismatch.status_code == 400
    assert r_mismatch.json()["detail"]["code"] == "category_mismatch"

    # Unknown product rejected
    r_unknown = client.post(
        "/api/v1/products/compare",
        json={"product_ids": ["oneplus-13r-12gb-256gb", "does-not-exist"]},
    )
    assert r_unknown.status_code == 404


@pytest.mark.parametrize(
    ("category", "priority"),
    [
        ("Smartphones", "battery"),
        ("Monitors", "gaming"),
        ("Headphones", "anc"),
        ("Headphones", "comfort"),
    ],
)
def test_preference_recommendations_and_insufficient_evidence_guard(
    tmp_path: Path, category: str, priority: str
) -> None:
    client, session_factory = _make_client(tmp_path)
    with session_factory() as db:
        seed_curated_catalog(db)

    res = client.post(
        "/api/v1/products/recommend",
        json={"category": category, "priority": priority},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["decision"] == "RECOMMENDED"
    assert body["recommended_product_id"] is not None
    assert len(body["ranked_products"]) == 4

    # High min_confidence on simulated data -> INSUFFICIENT_EVIDENCE instead of inventing winner
    res_low_conf = client.post(
        "/api/v1/products/recommend",
        json={"category": category, "priority": priority, "min_confidence": 0.80},
    )
    assert res_low_conf.status_code == 200
    assert res_low_conf.json()["decision"] == "INSUFFICIENT_EVIDENCE"
    assert res_low_conf.json()["recommended_product_id"] is None


def test_alternatives_endpoint_and_amazon_gate(tmp_path: Path) -> None:
    client, session_factory = _make_client(tmp_path, amazon_analysis_approved=False)
    with session_factory() as db:
        seed_curated_catalog(db)

    res = client.get("/api/v1/catalog/oneplus-13r-12gb-256gb/alternatives?priority=battery")
    assert res.status_code == 200
    body = res.json()
    assert body["category"] == "Smartphones"
    assert len(body["alternatives"]) == 2
    assert all(a["product_id"] != "oneplus-13r-12gb-256gb" for a in body["alternatives"])

    assert client.get("/api/v1/catalog/unknown-id/alternatives").status_code == 404

    with session_factory() as db:
        sony = db.get(CuratedProduct, "sony-wh-1000xm5")
        assert sony is not None
        sony.amazon_asin = "B09XS7JWHH"
        db.commit()

    assert client.get("/api/v1/catalog/sony-wh-1000xm5/score").status_code == 403
