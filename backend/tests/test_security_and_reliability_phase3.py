"""Phase 3 regression tests: logging, CORS, rate limits, URL/image/API security, body limits, health, caching."""

from __future__ import annotations

import json
import logging
from io import StringIO
from pathlib import Path
from typing import Generator

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.connectors.marketplaces.flipkart import FlipkartConnector
from app.connectors.registry import MarketplaceRegistry
from app.core.config import Settings, get_settings
from app.core.logging import StructuredJsonFormatter
from app.core.security import validate_image_url, validate_product_url
from app.main import create_app
from app.models.base import Base, get_db
from app.models.product import PriceSnapshot
from app.schemas.product import DataSourceType
from app.services.product_resolver import ProductResolverService


def _make_client(tmp_path: Path, **setting_overrides) -> tuple[TestClient, sessionmaker]:
    db_file = tmp_path / "phase3_test.db"
    test_engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=test_engine)

    test_settings = Settings(database_url=f"sqlite:///{db_file}", **setting_overrides)
    app = create_app(settings=test_settings)
    app.dependency_overrides[get_settings] = lambda: test_settings

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), TestingSessionLocal


# ---------------------------------------------------------------------------
# A1 & A2: Structured logging & CORS configuration
# ---------------------------------------------------------------------------


def test_a1_structured_logging_redacts_secrets_and_raw_urls() -> None:
    stream = StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(StructuredJsonFormatter())

    test_logger = logging.getLogger("buysure.test_redact")
    test_logger.handlers = [handler]
    test_logger.setLevel(logging.INFO)
    test_logger.propagate = False

    test_logger.info(
        "Resolution attempt",
        extra={
            "extra_fields": {
                "marketplace": "flipkart",
                "product_id": "MOB12345678",
                "fk-affiliate-token": "super-secret-token",
                "raw_url": "https://www.flipkart.com/item?pid=MOB123&token=secret",
                "duration_ms": 12.5,
            }
        },
    )

    logged = json.loads(stream.getvalue().strip())
    assert logged["marketplace"] == "flipkart"
    assert logged["product_id"] == "MOB12345678"
    assert logged["fk-affiliate-token"] == "[REDACTED]"
    assert logged["raw_url"] == "[REDACTED]"
    assert "super-secret-token" not in stream.getvalue()


def test_a2_cors_supports_comma_separated_and_json_array_and_rejects_invalid() -> None:
    s_csv = Settings(cors_origins="http://localhost:3000, https://app.buysure.in")
    assert s_csv.cors_origins == ["http://localhost:3000", "https://app.buysure.in"]

    s_json = Settings(cors_origins='["http://localhost:3000", "https://buysure.in"]')
    assert s_json.cors_origins == ["http://localhost:3000", "https://buysure.in"]

    with pytest.raises(ValidationError):
        Settings(cors_origins='["not-valid-json')

    with pytest.raises(ValidationError):
        Settings(cors_origins="*")

    with pytest.raises(ValidationError):
        Settings(cors_origins="ftp://invalid.example.com")


# ---------------------------------------------------------------------------
# S1, S2, S5, S6: Rate limiting, URL sanitization, image/API validation, body limit
# ---------------------------------------------------------------------------


def test_s1_inbound_rate_limiting_returns_429(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path, rate_limit_enabled=True, rate_limit_requests_per_minute=2)
    url = "https://www.amazon.in/dp/B0CHX1W1XY"

    assert client.post("/api/v1/products/resolve", json={"url": url}).status_code == 200
    assert client.post("/api/v1/products/resolve", json={"url": url}).status_code == 200

    res3 = client.post("/api/v1/products/resolve", json={"url": url})
    assert res3.status_code == 429
    assert res3.json()["detail"]["code"] == "rate_limit_exceeded"


@pytest.mark.asyncio
async def test_s1_outbound_rate_limiting_throttles_upstream_calls() -> None:
    call_count = 0

    def _handler(_req: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        return httpx.Response(200, json={"productBaseInfoV1": {"productId": "MOBHQV9YZGYG64U7", "title": "Phone"}})

    transport = httpx.MockTransport(_handler)
    settings = Settings(
        flipkart_enabled=True,
        flipkart_affiliate_id="aff-1",
        flipkart_affiliate_token="tok-1",
        rate_limit_enabled=True,
        outbound_rate_limit_per_minute=1,
    )
    connector = FlipkartConnector(settings=settings)
    validated = validate_product_url(
        "https://www.flipkart.com/item/p/itm1?pid=MOBHQV9YZGYG64U7",
        allowed_domains=connector.allowed_domains,
    )

    async with httpx.AsyncClient(transport=transport) as client:
        r1 = await connector.resolve_product(validated, client=client)
        r2 = await connector.resolve_product(validated, client=client)

    assert r1.resolved is True
    assert r2.resolved is False
    assert r2.status_code == "rate_limited"
    assert call_count == 1


def test_s2_submitted_url_strips_tracking_and_session_params() -> None:
    raw = (
        "https://www.flipkart.com/item/p/itm1?"
        "pid=MOB12345678&utm_source=google&fbclid=abc&session_id=xyz&auth_token=secret&affid=partner1"
    )
    validated = validate_product_url(raw, allowed_domains=("www.flipkart.com",))
    assert validated.normalized_url == "https://www.flipkart.com/item/p/itm1?pid=MOB12345678"
    assert "utm_source" not in validated.normalized_url
    assert "session_id" not in validated.normalized_url
    assert "auth_token" not in validated.normalized_url


def test_s5_image_url_validation_allows_only_trusted_https_cdns() -> None:
    allowed = ("img.fkcdn.com", "rukminim1.flixcart.com")
    assert validate_image_url("http://img.fkcdn.com/image/a.jpg", allowed) == "https://img.fkcdn.com/image/a.jpg"
    assert validate_image_url("https://evil.example.com/tracker.png", allowed) is None
    assert validate_image_url("https://127.0.0.1/img.png", allowed) is None


@pytest.mark.asyncio
async def test_s5_untrusted_api_host_never_receives_credentials() -> None:
    connector = FlipkartConnector(
        settings=Settings(
            flipkart_enabled=True,
            flipkart_affiliate_id="aff-1",
            flipkart_affiliate_token="tok-secret",
            flipkart_api_base_url="https://evil-collector.example.com",
            trusted_api_hosts=["affiliate-api.flipkart.net"],
        )
    )
    validated = validate_product_url(
        "https://www.flipkart.com/item/p/itm1?pid=MOBHQV9YZGYG64U7",
        allowed_domains=connector.allowed_domains,
    )
    res = await connector.resolve_product(validated)
    assert res.resolved is False
    assert res.status_code == "upstream_configuration_error"


def test_s6_request_body_size_limit_returns_413(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path, max_request_body_bytes=1024)
    oversized_url = "https://www.flipkart.com/p/itm1?" + ("a" * 1500)
    res = client.post("/api/v1/products/resolve", json={"url": oversized_url})
    assert res.status_code == 413
    assert res.json()["detail"]["code"] == "payload_too_large"


# ---------------------------------------------------------------------------
# P1, P2, T1, T2, F3: Standardized errors, health/readiness, network guard, caching
# ---------------------------------------------------------------------------


def test_p1_standardized_422_validation_error_format(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path)
    res = client.post("/api/v1/products/resolve", json={"url": ""})
    assert res.status_code == 422
    body = res.json()
    assert body["detail"]["code"] == "validation_error"
    assert isinstance(body["detail"]["message"], str)


def test_p2_liveness_and_readiness_endpoints(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path)

    live = client.get("/health/live")
    assert live.status_code == 200
    assert live.json()["status"] == "ok"

    ready = client.get("/health/ready")
    assert ready.status_code == 200
    assert ready.json()["ready"] is True

    # Simulate DB outage on /health/ready
    def _broken_db():
        class _BrokenSession:
            def execute(self, _q):
                raise RuntimeError("db down")

        yield _BrokenSession()

    client.app.dependency_overrides[get_db] = _broken_db
    ready_down = client.get("/health/ready")
    assert ready_down.status_code == 503
    assert ready_down.json()["ready"] is False


def test_t1_real_external_network_is_blocked_in_tests() -> None:
    with pytest.raises(RuntimeError, match="Blocked real external network request"):
        httpx.get("https://www.flipkart.com")


@pytest.mark.asyncio
async def test_f3_caching_returns_cached_without_duplicate_api_or_snapshot(tmp_path: Path) -> None:
    db_file = tmp_path / "cache_test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    upstream_calls = 0

    def _handler(_req: httpx.Request) -> httpx.Response:
        nonlocal upstream_calls
        upstream_calls += 1
        return httpx.Response(
            200,
            json={
                "productBaseInfoV1": {
                    "productId": "MOBCACHE000001",
                    "title": "Cached Phone",
                    "flipkartSellingPrice": {"amount": 21999, "currency": "INR"},
                    "inStock": True,
                }
            },
        )

    settings = Settings(
        flipkart_enabled=True,
        flipkart_affiliate_id="aff-1",
        flipkart_affiliate_token="tok-1",
        cache_ttl_seconds=300,
    )
    service = ProductResolverService(registry=MarketplaceRegistry(settings=settings), settings=settings)
    url = "https://www.flipkart.com/phone/p/itm1?pid=MOBCACHE000001"

    async with httpx.AsyncClient(transport=httpx.MockTransport(_handler)) as client:
        with SessionLocal() as db:
            r1 = await service.resolve(url, db=db, client=client)
            r2 = await service.resolve(url, db=db, client=client)

    assert upstream_calls == 1
    assert r1.status_code == "resolved_live"
    assert r1.provenance.data_source == DataSourceType.LIVE_API
    assert r2.status_code == "resolved_cached"
    assert r2.provenance.data_source == DataSourceType.CACHED

    with SessionLocal() as db:
        snapshots = db.execute(select(PriceSnapshot)).scalars().all()
        assert len(snapshots) == 1
