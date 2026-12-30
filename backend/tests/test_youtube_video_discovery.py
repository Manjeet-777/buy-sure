"""Tests for YouTube Data API v3 product video discovery, relevance filtering, caching, and API endpoint."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings, get_settings
from app.main import app
from app.models.base import Base, get_db
from app.models.product import Product, YouTubeVideoCache
from app.seed.seed_v2_importer import DEFAULT_SEED_V2_PATH, import_seed_v2
from app.services.youtube_video_service import (
    YouTubeVideoService,
    build_search_queries,
    evaluate_video_relevance,
    format_iso_duration,
    get_categories_for_product,
)


@pytest.fixture()
def yt_seeded_db(tmp_path: Path):
    db_file = tmp_path / "yt_test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)
    with TestingSessionLocal() as db:
        import_seed_v2(db, DEFAULT_SEED_V2_PATH)
    YouTubeVideoService.clear_memory_cache()
    yield TestingSessionLocal
    YouTubeVideoService.clear_memory_cache()
    engine.dispose()


def _make_product(
    pid: str = "mob-apple-iphone-17-256-black",
    brand: str = "Apple",
    model: str = "iPhone 17",
    title: str = "Apple iPhone 17 256GB (Black)",
    category: str = "mobile_phone",
    variant: dict | None = None,
) -> Product:
    return Product(
        id=pid,
        brand=brand,
        model=model,
        canonical_title=title,
        category_path=category,
        variant=variant or {"storage": "256GB", "colour": "Black"},
        specifications={},
        editorial={},
    )


def test_relevance_filtering_rejects_wrong_models_variants_and_comparisons() -> None:
    iphone17 = _make_product()

    assert evaluate_video_relevance(iphone17, "Apple iPhone 17 Unboxing & Full Review")[0] is True
    assert evaluate_video_relevance(iphone17, "iPhone 17 Camera & Battery Test after 30 days")[0] is True

    # Reject wrong model generation, Pro tier, generic brand, and comparison videos
    assert evaluate_video_relevance(iphone17, "Apple iPhone 16 Full Review in 2026")[0] is False
    assert evaluate_video_relevance(iphone17, "iPhone 17 Pro Unboxing & Camera Test")[0] is False
    assert evaluate_video_relevance(iphone17, "Apple Event Highlights & Ecosystem Guide")[0] is False
    assert evaluate_video_relevance(iphone17, "iPhone 17 vs Galaxy S26 Camera Comparison")[0] is False

    # Different storage variant is flagged as related_variant rather than exact_model
    accepted, match_kind, note = evaluate_video_relevance(iphone17, "Apple iPhone 17 128GB Unboxing")
    assert accepted is True
    assert match_kind == "related_variant"
    assert note is not None


def test_duration_formatting_and_category_awareness() -> None:
    assert format_iso_duration("PT12M34S") == "12:34"
    assert format_iso_duration("PT1H02M05S") == "1:02:05"
    assert format_iso_duration("invalid") is None

    phone_cats = get_categories_for_product(_make_product(category="mobile_phone"))
    assert "camera_test" in phone_cats and "refresh_rate_test" not in phone_cats

    monitor_cats = get_categories_for_product(_make_product(category="monitor"))
    assert "refresh_rate_test" in monitor_cats and "camera_test" not in monitor_cats


@pytest.mark.asyncio
async def test_missing_api_key_returns_honest_setup_state_and_fallback() -> None:
    product = _make_product()
    settings = Settings(youtube_api_key="")
    service = YouTubeVideoService(settings=settings)
    res = await service.get_product_videos(product)
    assert res.status == "missing_api_key"
    assert res.total_videos == 0
    assert "Apple+iPhone+17" in res.fallback_search_url


@pytest.mark.asyncio
async def test_deduplication_unavailable_filtering_and_cache_lifecycle(yt_seeded_db) -> None:
    calls: List[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path.endswith("/search"):
            return httpx.Response(
                200,
                json={
                    "items": [
                        {"id": {"videoId": "vid_exact_1"}, "snippet": {"title": "Apple iPhone 17 Unboxing", "description": ""}},
                        {"id": {"videoId": "vid_exact_1"}, "snippet": {"title": "Apple iPhone 17 Unboxing", "description": ""}},
                        {"id": {"videoId": "vid_pro_bad"}, "snippet": {"title": "Apple iPhone 17 Pro Review", "description": ""}},
                        {"id": {"videoId": "vid_unembed"}, "snippet": {"title": "Apple iPhone 17 Battery Test", "description": ""}},
                        {"id": {"videoId": "vid_private"}, "snippet": {"title": "Apple iPhone 17 Camera Test", "description": ""}},
                    ]
                },
            )
        if request.url.path.endswith("/videos"):
            return httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "id": "vid_exact_1",
                            "snippet": {
                                "title": "Apple iPhone 17 Unboxing",
                                "description": "Hands on unboxing",
                                "channelTitle": "TechChannel",
                                "channelId": "UC123",
                                "publishedAt": "2026-10-01T10:00:00Z",
                                "thumbnails": {"high": {"url": "https://i.ytimg.com/vi/vid_exact_1/hqdefault.jpg"}},
                            },
                            "contentDetails": {"duration": "PT10M15S"},
                            "statistics": {"viewCount": "125000", "likeCount": "4500"},
                            "status": {"privacyStatus": "public", "uploadStatus": "processed", "embeddable": True},
                        },
                        {
                            "id": "vid_unembed",
                            "snippet": {"title": "Apple iPhone 17 Battery Test", "channelTitle": "Test"},
                            "contentDetails": {"duration": "PT8M00S"},
                            "statistics": {"viewCount": "1000"},
                            "status": {"privacyStatus": "public", "uploadStatus": "processed", "embeddable": False},
                        },
                        {
                            "id": "vid_private",
                            "snippet": {"title": "Apple iPhone 17 Camera Test", "channelTitle": "Test"},
                            "contentDetails": {"duration": "PT9M00S"},
                            "statistics": {"viewCount": "1000"},
                            "status": {"privacyStatus": "private", "uploadStatus": "processed", "embeddable": True},
                        },
                    ]
                },
            )
        return httpx.Response(404)

    settings = Settings(youtube_api_key="test-secret-yt-key", youtube_cache_ttl_seconds=3600)
    service = YouTubeVideoService(settings=settings)
    transport = httpx.MockTransport(handler)

    with yt_seeded_db() as db:
        product = db.get(Product, "mob-apple-iphone-17-256-black")
        assert product is not None

        async with httpx.AsyncClient(transport=transport) as client:
            first = await service.get_product_videos(product, db=db, client=client)
            assert first.status == "success"
            assert first.cached is False
            assert first.total_videos == 1
            unbox = first.videos["unboxing"]
            assert len(unbox) == 1
            assert unbox[0].video_id == "vid_exact_1"
            assert unbox[0].duration == "10:15"
            assert unbox[0].view_count == 125000
            assert unbox[0].like_count == 4500

            call_count_after_first = len(calls)

            # Second call hits DB cache without any new YouTube HTTP calls
            second = await service.get_product_videos(product, db=db, client=client)
            assert second.cached is True
            assert second.total_videos == 1
            assert len(calls) == call_count_after_first

            # Expire cache row -> triggers fresh API call
            cache_row = db.execute(select(YouTubeVideoCache).where(YouTubeVideoCache.product_id == product.id)).scalar_one()
            cache_row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
            db.commit()

            third = await service.get_product_videos(product, db=db, client=client)
            assert third.cached is False
            assert len(calls) > call_count_after_first


@pytest.mark.asyncio
async def test_quota_exceeded_and_empty_results() -> None:
    product = _make_product()
    settings = Settings(youtube_api_key="test-key")
    service = YouTubeVideoService(settings=settings)

    quota_transport = httpx.MockTransport(
        lambda req: httpx.Response(
            403,
            json={"error": {"errors": [{"reason": "quotaExceeded"}]}},
        )
    )
    async with httpx.AsyncClient(transport=quota_transport) as client:
        res_quota = await service.get_product_videos(product, client=client)
        assert res_quota.status == "quota_exceeded"
        assert "test-key" not in res_quota.message

    empty_transport = httpx.MockTransport(lambda req: httpx.Response(200, json={"items": []}))
    YouTubeVideoService.clear_memory_cache()
    async with httpx.AsyncClient(transport=empty_transport) as client:
        res_empty = await service.get_product_videos(product, client=client)
        assert res_empty.status == "no_results"
        assert res_empty.total_videos == 0


def test_all_25_seeded_products_via_endpoint_with_mocked_youtube_and_without_youtube(yt_seeded_db) -> None:
    with DEFAULT_SEED_V2_PATH.open("r", encoding="utf-8") as fh:
        raw = json.load(fh)

    products_by_id = {p["id"]: p for p in raw["products"]}
    assert len(products_by_id) == 25

    def _override_get_db():
        db = yt_seeded_db()
        try:
            yield db
        finally:
            db.close()

    def _mock_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/search"):
            q = request.url.params.get("q", "")
            base_name = q.replace(" unboxing review", "").replace(" full review", "").strip()
            vid = f"vid_{abs(hash(base_name)) % 100000}"
            return httpx.Response(
                200,
                json={"items": [{"id": {"videoId": vid}, "snippet": {"title": f"{base_name} Unboxing & Review", "description": ""}}]},
            )
        if request.url.path.endswith("/videos"):
            vids = request.url.params.get("id", "").split(",")
            return httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "id": vid,
                            "snippet": {
                                "title": f"{request.url.params.get('id')} Review",
                                "channelTitle": "India Tech",
                                "publishedAt": "2026-11-15T12:00:00Z",
                            },
                            "contentDetails": {"duration": "PT8M42S"},
                            "statistics": {"viewCount": "54000"},
                            "status": {"privacyStatus": "public", "embeddable": True},
                        }
                        for vid in vids
                        if vid
                    ]
                },
            )
        return httpx.Response(404)

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_settings] = lambda: Settings(youtube_api_key="mock-key", youtube_cache_ttl_seconds=0)
    try:
        with TestClient(app) as client:
            # 1. Verify all 25 products build valid canonical search queries & category buckets
            with yt_seeded_db() as db:
                for pid in products_by_id:
                    prod = db.get(Product, pid)
                    assert prod is not None
                    queries = build_search_queries(prod)
                    assert len(queries) >= 2
                    cats = get_categories_for_product(prod)
                    assert len(cats) >= 4

            # 2. Verify GET /api/v1/products/{product_id}/videos responds cleanly for all 25 products
            app.state.http_client = httpx.AsyncClient(transport=httpx.MockTransport(_mock_handler))
            for pid in products_by_id:
                resp = client.get(f"/api/v1/products/{pid}/videos")
                assert resp.status_code == 200, pid
                body = resp.json()
                assert body["product_id"] == pid
                assert body["source"] == "YouTube"
                assert "mock-key" not in json.dumps(body)

            # 3. Unknown product returns 404
            missing = client.get("/api/v1/products/nonexistent-product/videos")
            assert missing.status_code == 404

            # 4. Product URL resolution still works when YOUTUBE_API_KEY is unset
            app.dependency_overrides[get_settings] = lambda: Settings(youtube_api_key="")
            fk_url = next(r["product_url"] for r in raw["marketplace_listings"] if r["marketplace"] == "flipkart")
            resolved = client.post("/api/v1/products/resolve", json={"url": fk_url})
            assert resolved.status_code == 200
            assert resolved.json()["resolved"] is True
    finally:
        app.dependency_overrides.clear()
