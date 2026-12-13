"""Health check response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Dict

from pydantic import BaseModel


class LivenessResponse(BaseModel):
    """Response schema for GET /health/live."""

    status: str
    service: str
    version: str
    timestamp: datetime


class ReadinessResponse(BaseModel):
    """Response schema for GET /health/ready."""

    status: str
    ready: bool
    database_connected: bool
    timestamp: datetime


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
