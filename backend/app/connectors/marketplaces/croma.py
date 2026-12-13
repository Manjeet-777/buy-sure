"""Croma connector skeleton (pending authorized Tata Digital / Croma partner API access)."""

from __future__ import annotations

import re
from typing import Optional

import httpx

from app.connectors.base import MarketplaceConnector
from app.core.security import ValidatedURL
from app.schemas.marketplace import ConnectorStatus
from app.schemas.product import ProductResolveResponse

# Standard Croma product URL: https://www.croma.com/<slug>/p/<numeric_id>
_CROMA_ID_RE = re.compile(r"/p/(\d{4,14})(?:[/?]|$)")


class CromaConnector(MarketplaceConnector):
    """Connector skeleton for Croma awaiting authorized partner API access."""

    code = "croma"
    name = "Croma"
    country_code = "IN"
    currency = "INR"
    allowed_domains = ("www.croma.com", "croma.com")
    integration_type = "Croma Partner API (Pending Access)"
    notes = "URL validation and SKU extraction active; live metadata disabled until official Croma API access is approved."

    def get_status(self) -> ConnectorStatus:
        return ConnectorStatus.PENDING_ACCESS

    def extract_product_id(self, validated_url: ValidatedURL) -> Optional[str]:
        match = _CROMA_ID_RE.search(validated_url.path)
        return match.group(1) if match else None

    async def resolve_product(
        self,
        validated_url: ValidatedURL,
        client: Optional[httpx.AsyncClient] = None,
    ) -> ProductResolveResponse:
        sku_id = self.extract_product_id(validated_url)
        return self.build_unavailable_response(
            validated_url=validated_url,
            external_product_id=sku_id,
            status_code="pending_access",
            message=(
                "Croma URL validated"
                + (f" (SKU: {sku_id})" if sku_id else "")
                + ", but live product retrieval is unavailable pending official Croma partner API access."
            ),
            provider_name=self.integration_type,
            notes="BuySure does not scrape Croma storefront pages.",
        )
