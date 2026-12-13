"""BuySure FastAPI modular monolith entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError

from app.api.health import router as health_router
from app.api.routes.marketplaces import router as marketplaces_router
from app.api.routes.products import router as products_router
from app.connectors.registry import MarketplaceRegistry
from app.core.config import get_settings
from app.models.base import SessionLocal, init_db
from app.models.marketplace import MarketplaceRecord


def _sync_marketplaces_table() -> None:
    """Ensure registered marketplaces are reflected in the marketplaces table."""
    registry = MarketplaceRegistry(settings=get_settings())
    with SessionLocal() as db:
        for connector in registry.list_connectors():
            existing = db.get(MarketplaceRecord, connector.code)
            if existing is None:
                try:
                    with db.begin_nested():
                        db.add(
                            MarketplaceRecord(
                                code=connector.code,
                                name=connector.name,
                                country_code=connector.country_code,
                                currency=connector.currency,
                                connector_status=connector.get_status().value,
                                allowed_domains=list(connector.allowed_domains),
                            )
                        )
                        db.flush()
                except IntegrityError:
                    existing = db.get(MarketplaceRecord, connector.code)
            if existing is not None:
                existing.name = connector.name
                existing.country_code = connector.country_code
                existing.currency = connector.currency
                existing.connector_status = connector.get_status().value
                existing.allowed_domains = list(connector.allowed_domains)
        db.commit()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    _sync_marketplaces_table()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="India-first multi-marketplace product intelligence API (Milestone 1).",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    app.include_router(health_router)
    app.include_router(marketplaces_router)
    app.include_router(products_router)

    return app


app = create_app()
