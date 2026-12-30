"""Integration tests for FastAPI endpoints and database provenance persistence."""

from pathlib import Path
from typing import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.main import create_app
from app.models.base import Base, get_db
from app.models.product import PriceSnapshot, ProductListing, ResolutionLog


def _create_test_client(tmp_path: Path, **setting_overrides) -> tuple[TestClient, sessionmaker]:
    db_file = tmp_path / "test_buysure.db"
    test_engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=test_engine)

    test_settings = Settings(database_url=f"sqlite:///{db_file}", **setting_overrides)

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: test_settings

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), TestingSessionLocal


def test_health_endpoint(tmp_path: Path) -> None:
    client, _ = _create_test_client(tmp_path)
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database_connected"] is True
    assert len(body["connectors_summary"]) == 6


def test_list_marketplaces_endpoint(tmp_path: Path) -> None:
    client, _ = _create_test_client(tmp_path)
    res = client.get("/api/v1/marketplaces")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 6
    codes = {m["code"] for m in body["marketplaces"]}
    assert codes == {"flipkart", "amazon_in", "myntra", "meesho", "croma", "reliance_digital"}


def test_resolve_endpoint_handles_all_six_marketplaces_and_logs(tmp_path: Path) -> None:
    client, session_factory = _create_test_client(tmp_path)
    cases = [
        ("https://www.flipkart.com/item/p/itm1?pid=MOBSAMPLE00001", "flipkart", "credentials_required", "MOBSAMPLE00001"),
        ("https://www.amazon.in/dp/B0CHX1W1XY", "amazon_in", "credentials_required", "B0CHX1W1XY"),
        ("https://www.myntra.com/shoes/brand/run/24681357/buy", "myntra", "pending_access", "24681357"),
        ("https://www.meesho.com/kurta/p/5abcde", "meesho", "pending_access", "5abcde"),
        ("https://www.croma.com/tv/p/301234", "croma", "pending_access", "301234"),
        ("https://www.reliancedigital.in/tab/p/493838383", "reliance_digital", "pending_access", "493838383"),
    ]

    for url, expected_mp, expected_status, expected_id in cases:
        res = client.post("/api/v1/products/resolve", json={"url": url})
        assert res.status_code == 200
        body = res.json()
        assert body["resolved"] is False
        assert body["marketplace_code"] == expected_mp
        assert body["status_code"] == expected_status
        assert body["external_product_id"] == expected_id
        assert body["provenance"]["data_source"] == "unavailable"

    with session_factory() as db:
        logs = db.execute(select(ResolutionLog)).scalars().all()
        assert len(logs) == 6
        listings = db.execute(select(ProductListing)).scalars().all()
        assert len(listings) == 0


def test_resolve_endpoint_rejects_ssrf_url_with_400(tmp_path: Path) -> None:
    client, _ = _create_test_client(tmp_path)
    res = client.post("/api/v1/products/resolve", json={"url": "https://169.254.169.254/latest/meta-data"})
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "ip_literal_disallowed"


def test_persistence_when_live_product_resolved(tmp_path: Path) -> None:
    """Verify live normalized response persists ProductListing and PriceSnapshot rows."""
    import httpx
    from app.connectors.registry import MarketplaceRegistry
    from app.services.product_resolver import ProductResolverService

    _, session_factory = _create_test_client(tmp_path)
    settings = Settings(flipkart_enabled=True, flipkart_affiliate_id="id1", flipkart_affiliate_token="tok1")
    registry = MarketplaceRegistry(settings=settings)
    service = ProductResolverService(registry=registry)

    payload = {
        "productBaseInfoV1": {
            "productId": "MOBPERSIST12345",
            "title": "Persisted Phone",
            "flipkartSellingPrice": {"amount": 15000, "currency": "INR"},
            "maximumRetailPrice": {"amount": 18000, "currency": "INR"},
            "inStock": True,
        }
    }
    transport = httpx.MockTransport(lambda _req: httpx.Response(200, json=payload))

    import asyncio

    async def _run():
        async with httpx.AsyncClient(base_url="https://affiliate-api.flipkart.net", transport=transport) as http_client:
            with session_factory() as db:
                return await service.resolve(
                    "https://www.flipkart.com/phone/p/itm99?pid=MOBPERSIST12345",
                    db=db,
                    client=http_client,
                )

    res = asyncio.run(_run())
    assert res.resolved is True

    with session_factory() as db:
        listing = db.execute(select(ProductListing)).scalar_one()
        snapshot = db.execute(select(PriceSnapshot)).scalar_one()
        assert listing.external_product_id == "MOBPERSIST12345"
        assert listing.data_source == "live_api"
        assert float(snapshot.selling_price) == 15000.0


def test_resolve_endpoint_handles_database_failure_with_503(tmp_path: Path, monkeypatch) -> None:
    from sqlalchemy.exc import SQLAlchemyError

    client, _ = _create_test_client(tmp_path)

    def _fail_commit(self):
        raise SQLAlchemyError("simulated db outage")

    monkeypatch.setattr(Session, "commit", _fail_commit)

    res = client.post(
        "/api/v1/products/resolve",
        json={"url": "https://www.amazon.in/dp/B0CHX1W1XY"},
    )
    assert res.status_code == 503
    assert res.json()["detail"]["code"] == "database_error"
