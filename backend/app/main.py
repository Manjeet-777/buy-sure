"""BuySure FastAPI modular monolith entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Optional

import httpx
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.health import router as health_router
from app.api.routes.analysis import router as analysis_router
from app.api.routes.catalog import router as catalog_router
from app.api.routes.intelligence import router as intelligence_router
from app.api.routes.marketplaces import router as marketplaces_router
from app.api.routes.products import router as products_router
from app.connectors.registry import MarketplaceRegistry
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging, get_logger
from app.models.base import SessionLocal, init_db
from app.models.marketplace import MarketplaceRecord

logger = get_logger("main")


class RequestBodySizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject oversized request bodies before JSON/Pydantic parsing (S6)."""

    def __init__(self, app, max_bytes: int) -> None:
        super().__init__(app)
        self.max_bytes = max_bytes

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > self.max_bytes:
                    return JSONResponse(
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                        content={
                            "detail": {
                                "code": "payload_too_large",
                                "message": f"Request body exceeds maximum allowed size of {self.max_bytes} bytes.",
                            }
                        },
                    )
            except ValueError:
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={
                        "detail": {
                            "code": "invalid_content_length",
                            "message": "Invalid Content-Length header.",
                        }
                    },
                )

        body = await request.body()
        if len(body) > self.max_bytes:
            return JSONResponse(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                content={
                    "detail": {
                        "code": "payload_too_large",
                        "message": f"Request body exceeds maximum allowed size of {self.max_bytes} bytes.",
                    }
                },
            )
        return await call_next(request)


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
async def lifespan(app_instance: FastAPI):
    settings = get_settings()
    init_db()
    _sync_marketplaces_table()
    http_client = httpx.AsyncClient(
        timeout=httpx.Timeout(settings.request_timeout_seconds),
        follow_redirects=False,
        headers={"Accept": "application/json", "User-Agent": "BuySure/0.1 (+authorized-api-client)"},
    )
    app_instance.state.http_client = http_client
    try:
        yield
    finally:
        await http_client.aclose()


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="India-first multi-marketplace product intelligence API (Milestone 1).",
        lifespan=lifespan,
    )

    app.add_middleware(RequestBodySizeLimitMiddleware, max_bytes=settings.max_request_body_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = exc.errors()
        first_msg = errors[0].get("msg", "Invalid request payload.") if errors else "Invalid request payload."
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": {"code": "validation_error", "message": first_msg}},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
        logger.error("Unhandled internal exception", extra={"extra_fields": {"error_code": "internal_error"}})
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": {"code": "internal_error", "message": "An unexpected internal error occurred."}},
        )

    app.include_router(health_router)
    app.include_router(marketplaces_router)
    app.include_router(products_router)
    app.include_router(analysis_router)
    app.include_router(catalog_router)
    app.include_router(intelligence_router)

    return app


app = create_app()
