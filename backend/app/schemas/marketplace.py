"""Schemas for marketplace capabilities and status reporting."""

from __future__ import annotations

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class ConnectorStatus(str, Enum):
    """Operational state of a marketplace connector."""

    LIVE = "live"
    CREDENTIALS_REQUIRED = "credentials_required"
    PENDING_ACCESS = "pending_access"
    DISABLED = "disabled"


class MarketplaceInfo(BaseModel):
    """Public metadata describing a supported marketplace connector."""

    code: str
    name: str
    country_code: str = "IN"
    currency: str = "INR"
    allowed_domains: List[str] = Field(default_factory=list)
    connector_status: ConnectorStatus
    integration_type: str
    notes: Optional[str] = None


class MarketplacesResponse(BaseModel):
    """Response schema for GET /api/v1/marketplaces."""

    marketplaces: List[MarketplaceInfo]
    total: int
