"""Integration tests for BuySure seed_v2 dataset import and exact URL resolution."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.main import app
from app.models.base import Base, get_db
from app.models.product import PriceSnapshot, Product, ProductListing
from app.models.review import CustomerReview
from app.seed.seed_v2_importer import DEFAULT_SEED_V2_PATH, import_seed_v2


@pytest.fixture()
def seed_v2_client(tmp_path: Path):
    db_file = tmp_path / "seed_v2_test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    with TestingSessionLocal() as db:
        import_seed_v2(db, DEFAULT_SEED_V2_PATH)

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as client:
        yield client, TestingSessionLocal
    app.dependency_overrides.clear()
    engine.dispose()


def _load_seed_json() -> dict:
    with DEFAULT_SEED_V2_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def test_seed_v2_importer_is_idempotent_with_exact_counts(tmp_path: Path) -> None:
    db_file = tmp_path / "idempotent_seed.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    with TestingSessionLocal() as db:
        first = import_seed_v2(db, DEFAULT_SEED_V2_PATH)
        second = import_seed_v2(db, DEFAULT_SEED_V2_PATH)

        assert first == {
            "products": 25,
            "listings": 50,
            "reviews": 15,
            "demo_reviews": 75,
            "demo_price_points": 150,
        }
        assert second == first
        assert db.scalar(select(func.count()).select_from(Product)) == 25
        assert db.scalar(select(func.count()).select_from(ProductListing)) == 50
        assert db.scalar(select(func.count()).select_from(CustomerReview).where(CustomerReview.is_synthetic.is_(False))) == 15
        assert db.scalar(select(func.count()).select_from(CustomerReview).where(CustomerReview.is_synthetic.is_(True))) == 75
        assert db.scalar(select(func.count()).select_from(PriceSnapshot).where(PriceSnapshot.is_synthetic.is_(True))) == 150

    engine.dispose()


def test_all_25_flipkart_urls_resolve_to_exact_product_and_listing(seed_v2_client) -> None:
    client, _ = seed_v2_client
    raw = _load_seed_json()
    products_by_id = {p["id"]: p for p in raw["products"]}
    flipkart_listings = [row for row in raw["marketplace_listings"] if row["marketplace"] == "flipkart"]
    assert len(flipkart_listings) == 25

    for listing in flipkart_listings:
        url = listing["product_url"]
        assert url
        resp = client.post("/api/v1/products/resolve", json={"url": url})
        assert resp.status_code == 200, f"Failed for {url}: {resp.text}"
        body = resp.json()

        expected_product = products_by_id[listing["product_id"]]
        assert body["resolved"] is True
        assert body["status_code"] == "resolved_seed_database"
        assert body["resolution_source"] == "seed_database"
        assert body["data_mode"] == "sample_database"
        assert body["is_live"] is False
        assert body["listing_status"] == "historical_marketplace_snapshot_not_live"
        assert body["product_id"] == listing["product_id"]
        assert body["listing_id"] == listing["id"]

        assert body["seed_product"]["description"] == expected_product["description"]
        assert body["seed_product"]["variant"] == expected_product["variant"]
        assert body["seed_product"]["specifications"] == expected_product["specifications"]

        editorial = body["seed_product"]["editorial"]
        for list_field in (
            "best_for",
            "not_ideal_for",
            "best_use_cases",
            "who_should_buy",
            "who_should_avoid",
            "key_strengths",
            "main_disadvantages",
            "strengths_from_specifications",
            "tradeoffs_from_specifications",
            "buying_considerations",
            "questions_to_consider",
            "tags",
        ):
            assert isinstance(editorial[list_field], list), f"{list_field} must be a list for {listing['product_id']}"
            assert all(isinstance(item, str) for item in editorial[list_field])

        assert editorial["assessment_source_label"] == "AI-generated product assessment"
        assert len(editorial["key_strengths"]) >= 4
        assert len(editorial["main_disadvantages"]) >= 3
        assert len(editorial["best_use_cases"]) >= 3
        assert len(editorial["buying_considerations"]) >= 2
        assert len(editorial["questions_to_consider"]) >= 2
        for text_field in (
            "overview",
            "performance_assessment",
            "build_quality_assessment",
            "feature_usability_assessment",
            "value_for_money",
            "final_recommendation",
        ):
            assert isinstance(editorial[text_field], str) and len(editorial[text_field].strip()) > 10

        # Sentiment & review_insights must come ONLY from sourced_reviews, never demo_reviews
        if body["sourced_reviews"]:
            assert body["review_insights"] is not None
            assert body["review_insights"]["review_count"] == len(body["sourced_reviews"])
        else:
            assert body["review_insights"] is None

        seed_listing = body["seed_listing"]
        assert seed_listing["rating_count"] == listing["rating_count"]
        assert seed_listing["written_review_count"] == listing["written_review_count"]
        if listing["current_price"] is None:
            assert seed_listing["current_price"] is None
        else:
            assert float(seed_listing["current_price"]) == float(listing["current_price"])

        # Synthetic demo history/reviews must never drive factual price_summary or trigger BUY
        assert body["price_summary"] is None
        assert body["recommendation"]["decision"] != "BUY"
        assert body["recommendation"]["decision"] in ("INSUFFICIENT DATA", "WAIT")
        for pt in body["demo_price_history"]:
            assert pt["is_synthetic"] is True
        for rev in body["demo_reviews"]:
            assert rev["is_synthetic"] is True
            assert "DEMO" in rev["display_label"]
        for rev in body["sourced_reviews"]:
            assert rev["is_synthetic"] is False
            assert rev["quoted_verbatim"] is False


def test_amazon_search_links_are_not_resolved_as_exact_listings(seed_v2_client) -> None:
    client, _ = seed_v2_client
    raw = _load_seed_json()
    flipkart_listing = next(row for row in raw["marketplace_listings"] if row["marketplace"] == "flipkart")
    amazon_listing = next(
        row
        for row in raw["marketplace_listings"]
        if row["marketplace"] == "amazon_in" and row["product_id"] == flipkart_listing["product_id"]
    )
    assert amazon_listing["product_url"] is None
    assert amazon_listing["listing_kind"] == "marketplace_search_link_not_product_listing"

    # Flipkart match includes sibling Amazon listing as unverified
    resp = client.post("/api/v1/products/resolve", json={"url": flipkart_listing["product_url"]})
    assert resp.status_code == 200
    siblings = resp.json()["sibling_listings"]
    amz_sib = next(s for s in siblings if s["marketplace"] == "amazon_in")
    assert amz_sib["product_url"] is None
    assert amz_sib["listing_kind"] == "marketplace_search_link_not_product_listing"

    # Submitting an Amazon search URL directly must NOT resolve to a seed product
    search_resp = client.post("/api/v1/products/resolve", json={"url": amazon_listing["search_url"]})
    assert search_resp.status_code in (200, 400, 422)
    if search_resp.status_code == 200:
        assert search_resp.json()["resolution_source"] != "seed_database"
        assert search_resp.json()["resolved"] is False


def test_tracking_params_normalize_without_merging_distinct_variants(seed_v2_client) -> None:
    client, _ = seed_v2_client
    base_url = "https://www.flipkart.com/samsung-galaxy-f07-green-64-gb/p/itm351e5b1fba4c1"
    tracked_url = f"{base_url}/?utm_source=test&fbclid=xyz123"

    r1 = client.post("/api/v1/products/resolve", json={"url": base_url})
    r2 = client.post("/api/v1/products/resolve", json={"url": tracked_url})
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json()["product_id"] == r2.json()["product_id"] == "mob-samsung-galaxy-f07-4-64"

    # Unknown valid Flipkart URL must fall through to existing unavailable/live connector flow (not seed)
    unknown_url = "https://www.flipkart.com/some-unknown-product/p/itm0000000000000"
    r_unknown = client.post("/api/v1/products/resolve", json={"url": unknown_url})
    assert r_unknown.status_code == 200
    assert r_unknown.json()["resolved"] is False
    assert r_unknown.json()["resolution_source"] is None


@pytest.mark.parametrize(
    "bad_url",
    [
        "http://www.flipkart.com/samsung-galaxy-f07-green-64-gb/p/itm351e5b1fba4c1",
        "https://localhost/p/itm351e5b1fba4c1",
        "https://127.0.0.1/p/itm351e5b1fba4c1",
        "https://evil.example.com/p/itm351e5b1fba4c1",
        "not-a-valid-url",
    ],
)
def test_invalid_and_ssrf_urls_are_rejected(seed_v2_client, bad_url: str) -> None:
    client, _ = seed_v2_client
    resp = client.post("/api/v1/products/resolve", json={"url": bad_url})
    assert resp.status_code in (400, 422)


def test_seed_editorial_details_normalizes_string_json_null_and_unexpected_values() -> None:
    from app.schemas.product import SeedEditorialDetails

    parsed = SeedEditorialDetails(
        best_for="PC gaming and RGB setups",
        not_ideal_for='["Silent office clicks", "Wireless travel"]',
        strengths_from_specifications=["8000 DPI", "LIGHTSYNC RGB"],
        tradeoffs_from_specifications=None,
        tags={"unexpected": "dict"},
    )
    assert parsed.best_for == ["PC gaming and RGB setups"]
    assert parsed.not_ideal_for == ["Silent office clicks", "Wireless travel"]
    assert parsed.strengths_from_specifications == ["8000 DPI", "LIGHTSYNC RGB"]
    assert parsed.tradeoffs_from_specifications == []
    assert parsed.tags == []
