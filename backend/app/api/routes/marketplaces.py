"""Marketplace listing endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.connectors.registry import MarketplaceRegistry
from app.core.config import Settings, get_settings
from app.schemas.marketplace import MarketplacesResponse

router = APIRouter(prefix="/api/v1/marketplaces", tags=["marketplaces"])


@router.get("", response_model=MarketplacesResponse)
def list_marketplaces(settings: Settings = Depends(get_settings)) -> MarketplacesResponse:
    """List all supported marketplaces, allowlisted domains, and connector states."""
    registry = MarketplaceRegistry(settings=settings)
    items = [connector.to_info() for connector in registry.list_connectors()]
    return MarketplacesResponse(marketplaces=items, total=len(items))
