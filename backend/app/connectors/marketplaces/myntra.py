"""Myntra connector skeleton (pending authorized partner/affiliate API access)."""

from __future__ import annotations

import re
from typing import Optional

import httpx

from app.connectors.base import MarketplaceConnector
from app.core.security import ValidatedURL
from app.schemas.marketplace import ConnectorStatus
from app.schemas.product import ProductResolveResponse

# Standard Myntra product URL ends with /<numeric_style_id>/buy
_MYNTRA_ID_RE = re.compile(r"/(\d{5,14})(?:/buy)?/?$", re.IGNORECASE)


class MyntraConnector(MarketplaceConnector):
    """Connector skeleton for Myntra awaiting authorized API access."""

    code = "myntra"
    name = "Myntra"
    country_code = "IN"
    currency = "INR"
    allowed_domains = ("www.myntra.com", "myntra.com", "m.myntra.com")
    integration_type = "Myntra Partner API (Pending Access)"
    notes = "URL validation and style ID extraction active; live metadata disabled until partner API access is approved."

    def get_status(self) -> ConnectorStatus:
        return ConnectorStatus.PENDING_ACCESS

    def extract_product_id(self, validated_url: ValidatedURL) -> Optional[str]:
        match = _MYNTRA_ID_RE.search(validated_url.path)
        return match.group(1) if match else None

    async def resolve_product(
        self,
        validated_url: ValidatedURL,
        client: Optional[httpx.AsyncClient] = None,
    ) -> ProductResolveResponse:
        style_id = self.extract_product_id(validated_url)
        return self.build_unavailable_response(
            validated_url=validated_url,
            external_product_id=style_id,
            status_code="pending_access",
            message=(
                "Myntra URL validated"
                + (f" (Style ID: {style_id})" if style_id else "")
                + ", but live product retrieval is unavailable pending official Myntra partner API access."
            ),
            provider_name=self.integration_type,
            notes="BuySure does not scrape Myntra storefront pages.",
        )
