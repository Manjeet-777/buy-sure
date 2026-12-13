"""Health check response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Dict

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response schema for GET /health."""

    status: str
    service: str
    version: str
    environment: str
    database_connected: bool
    database_dialect: str
    connectors_summary: Dict[str, str]
    timestamp: datetime
