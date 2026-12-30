"""Comprehensive Phase 2 tests for Product-Specific Review Intelligence across all 12 curated products."""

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
from app.seed.loader import load_seed_entries, load_simulated_reviews_for_product, seed_curated_catalog
from app.services.review_analyzer import compute_evidence_confidence


def _make_client(tmp_path: Path, **overrides) -> tuple[TestClient, sessionmaker]:
    db_file = tmp_path / "phase2_intel.db"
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


def test_all_12_products_have_simulated_datasets_and_intelligence(tmp_path: Path) -> None:
    client, session_factory = _make_client(tmp_path)
    with session_factory() as db:
        seed_curated_catalog(db)

    entries = load_seed_entries()
    assert len(entries) == 12

    for entry in entries:
        pid = entry["id"]
        sim_reviews = load_simulated_reviews_for_product(pid)
        assert len(sim_reviews) >= 5, f"{pid} should have at least 5 simulated reviews"
        languages = {r.get("language_hint") for r in sim_reviews}
        assert "en" in languages and "hinglish" in languages

        res = client.get(f"/api/v1/catalog/{pid}/intelligence")
        assert res.status_code == 200
        body = res.json()
        assert body["product_id"] == pid
        assert body["is_simulated"] is True
        assert body["data_source_label"] == "SIMULATED_TEST_REVIEWS"
        assert body["total_analyzed_reviews"] == len(sim_reviews)
        assert body["confidence_calibrated"] is False
        assert 0.0 < body["evidence_confidence"] <= 0.45
        assert len(body["aspect_findings"]) >= 3
        assert body["recommendation"]["decision"] in ("BUY", "WAIT", "AVOID", "INSUFFICIENT DATA")


def test_category_specific_aspects_and_complaint_severity(tmp_path: Path) -> None:
    client, session_factory = _make_client(tmp_path)
    with session_factory() as db:
        seed_curated_catalog(db)

    # Smartphones: Redmi Note 13 Pro 5G has repeated software/battery/heating complaints
    res_phone = client.get("/api/v1/catalog/redmi-note-13-pro-5g-8gb-128gb/intelligence")
    assert res_phone.status_code == 200
    phone_body = res_phone.json()
    phone_aspects = {a["aspect_name"] for a in phone_body["aspect_findings"]}
    assert {"Display", "Software", "Battery", "Heating"} & phone_aspects
    assert any(sev in ("high", "critical") for sev in phone_body["complaint_severity"].values())

    # Monitors: LG 27GN800-B has Ergonomics complaints and Refresh Rate praise
    res_mon = client.get("/api/v1/catalog/lg-ultragear-27gn800-b-27/intelligence")
    assert res_mon.status_code == 200
    mon_aspects = {a["aspect_name"]: a["sentiment"] for a in res_mon.json()["aspect_findings"]}
    assert mon_aspects.get("Refresh Rate") == "positive"
    assert mon_aspects.get("Ergonomics") == "negative"

    # Headphones: boAt Rockerz 450 has high/critical Comfort/Durability/Microphone complaints
    res_hp = client.get("/api/v1/catalog/boat-rockerz-450/intelligence")
    assert res_hp.status_code == 200
    hp_body = res_hp.json()
    hp_aspects = {a["aspect_name"] for a in hp_body["aspect_findings"]}
    assert {"Comfort", "Microphone", "Durability"} & hp_aspects
    assert any(sev in ("high", "critical") for sev in hp_body["complaint_severity"].values())


def test_unknown_product_returns_404_and_amazon_gate_is_enforced(tmp_path: Path) -> None:
    client, session_factory = _make_client(tmp_path, amazon_analysis_approved=False)
    with session_factory() as db:
        seed_curated_catalog(db)
        sony = db.get(CuratedProduct, "sony-wh-1000xm5")
        assert sony is not None
        sony.amazon_asin = "B09XS7JWHH"
        db.commit()

    assert client.get("/api/v1/catalog/unknown-product-xyz/intelligence").status_code == 404

    res_gated = client.get("/api/v1/catalog/sony-wh-1000xm5/intelligence")
    assert res_gated.status_code == 403
    assert res_gated.json()["detail"]["code"] == "analysis_permission_required"


def test_evidence_confidence_formula_and_missing_review_edge_case() -> None:
    zero_score, zero_exp = compute_evidence_confidence(
        review_count=0,
        aspects_covered=0,
        total_category_aspects=7,
        source_type="user_provided",
    )
    assert zero_score == 0.0
    assert "0.00" in zero_exp

    sim_score, _ = compute_evidence_confidence(
        review_count=20,
        aspects_covered=7,
        total_category_aspects=7,
        source_type="simulated_test_reviews",
    )
    user_score, _ = compute_evidence_confidence(
        review_count=20,
        aspects_covered=7,
        total_category_aspects=7,
        source_type="user_provided",
    )
    auth_score, _ = compute_evidence_confidence(
        review_count=20,
        aspects_covered=7,
        total_category_aspects=7,
        source_type="authorized_api",
    )
    assert sim_score == 0.45
    assert user_score == 0.75
    assert auth_score == 1.0


def test_ingest_reviews_exposes_confidence_severity_and_provenance(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path)
    res = client.post(
        "/api/v1/products/ingest-reviews",
        json={
            "source_type": "user_provided",
            "source_label": "User pasted",
            "reviews": [
                {"text": "Battery drains fast and phone is overheating."},
                {"text": "Battery drains fast and phone is overheating."},  # duplicate
                {"text": "Battery is dead after two weeks, terrible issue."},
                {"text": "Display is crisp and bright."},
            ],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["is_simulated"] is False
    assert body["data_source_label"] == "USER_PROVIDED_REVIEWS"
    assert body["ingested_count"] == 3
    assert body["duplicate_count"] == 1
    assert body["confidence_calibrated"] is False
    assert body["evidence_confidence"] > 0
    assert len(body["complaint_severity"]) >= 1
