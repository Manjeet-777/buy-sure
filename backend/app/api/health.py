"""Health, liveness, and readiness endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.connectors.registry import MarketplaceRegistry
from app.core.config import Settings, get_settings
from app.models.base import get_db
from app.schemas.health import HealthResponse, LivenessResponse, ReadinessResponse

router = APIRouter(tags=["health"])


def _check_database(db: Session) -> bool:
    try:
        db.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


@router.get("/health/live", response_model=LivenessResponse)
def liveness_check(settings: Settings = Depends(get_settings)) -> LivenessResponse:
    """Process liveness probe (never checks external dependencies or exposes internal details)."""
    return LivenessResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/health/ready", response_model=ReadinessResponse)
def readiness_check(db: Session = Depends(get_db)):
    """Database readiness probe returning HTTP 503 when the database is unavailable."""
    db_connected = _check_database(db)
    payload = ReadinessResponse(
        status="ready" if db_connected else "not_ready",
        ready=db_connected,
        database_connected=db_connected,
        timestamp=datetime.now(timezone.utc),
    )
    if not db_connected:
        return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content=payload.model_dump(mode="json"))
    return payload


@router.get("/health", response_model=HealthResponse)
def health_check(
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
):
    """Return service health, database readiness, and connector status summary."""
    db_connected = _check_database(db)
    registry = MarketplaceRegistry(settings=settings)
    connectors_summary = {c.code: c.get_status().value for c in registry.list_connectors()}

    payload = HealthResponse(
        status="ok" if db_connected else "degraded",
        service=settings.app_name,
        version=settings.app_version,
        environment="configured",
        database_connected=db_connected,
        database_dialect="configured" if db_connected else "unavailable",
        connectors_summary=connectors_summary,
        timestamp=datetime.now(timezone.utc),
    )
    if not db_connected:
        return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content=payload.model_dump(mode="json"))
    return payload
