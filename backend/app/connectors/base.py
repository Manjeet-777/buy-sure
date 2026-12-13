"""Base interface and shared types for independent marketplace connectors."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Optional, Tuple

import httpx

from app.core.security import ValidatedURL
from app.schemas.marketplace import ConnectorStatus, MarketplaceInfo
from app.schemas.product import (
    DataSourceType,
    ProductResolveResponse,
    ProvenanceMetadata,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MarketplaceConnector(ABC):
    """Abstract contract for every BuySure marketplace connector (India & future international)."""

    code: str
    name: str
    country_code: str = "IN"
    currency: str = "INR"
    allowed_domains: Tuple[str, ...]
    integration_type: str
    notes: str = ""

    @abstractmethod
    def get_status(self) -> ConnectorStatus:
        """Return current operational state based on authorization and credentials."""

    @abstractmethod
    def extract_product_id(self, validated_url: ValidatedURL) -> Optional[str]:
        """Extract canonical marketplace product ID locally from the validated URL."""

    @abstractmethod
    async def resolve_product(
        self,
        validated_url: ValidatedURL,
        client: Optional[httpx.AsyncClient] = None,
    ) -> ProductResolveResponse:
        """Resolve product metadata from an authorized API or return an honest unavailable state."""

    def matches_hostname(self, hostname: str) -> bool:
        normalized = hostname.lower().rstrip(".")
        return normalized in {d.lower().rstrip(".") for d in self.allowed_domains}

    def to_info(self) -> MarketplaceInfo:
        return MarketplaceInfo(
            code=self.code,
            name=self.name,
            country_code=self.country_code,
            currency=self.currency,
            allowed_domains=list(self.allowed_domains),
            connector_status=self.get_status(),
            integration_type=self.integration_type,
            notes=self.notes or None,
        )

    def build_unavailable_response(
        self,
        validated_url: ValidatedURL,
        external_product_id: Optional[str],
        status_code: str,
        message: str,
        provider_name: str,
        notes: Optional[str] = None,
    ) -> ProductResolveResponse:
        """Helper to construct a consistent, honest unavailable-data response."""
        return ProductResolveResponse(
            resolved=False,
            status_code=status_code,
            message=message,
            marketplace_code=self.code,
            marketplace_name=self.name,
            external_product_id=external_product_id,
            normalized_url=validated_url.normalized_url,
            product=None,
            provenance=ProvenanceMetadata(
                data_source=DataSourceType.UNAVAILABLE,
                connector_status=self.get_status(),
                retrieved_at=utcnow(),
                provider_name=provider_name,
                notes=notes,
            ),
        )
