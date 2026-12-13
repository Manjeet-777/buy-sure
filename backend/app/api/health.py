"""Health check endpoint."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.connectors.registry import MarketplaceRegistry
from app.core.config import Settings, get_settings
from app.models.base import get_db
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> HealthResponse:
    """Return service health, database connectivity, and connector status summary."""
    db_connected = False
    dialect = "unknown"
    try:
        db.execute(text("SELECT 1"))
        db_connected = True
        if db.bind is not None:
            dialect = db.bind.dialect.name
    except Exception:
        db_connected = False

    registry = MarketplaceRegistry(settings=settings)
    connectors_summary = {c.code: c.get_status().value for c in registry.list_connectors()}

    return HealthResponse(
        status="ok" if db_connected else "degraded",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        database_connected=db_connected,
        database_dialect=dialect,
        connectors_summary=connectors_summary,
        timestamp=datetime.now(timezone.utc),
    )
