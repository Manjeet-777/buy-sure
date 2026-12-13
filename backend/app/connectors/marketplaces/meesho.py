"""Meesho connector skeleton (pending authorized partner API access)."""

from __future__ import annotations

import re
from typing import Optional

import httpx

from app.connectors.base import MarketplaceConnector
from app.core.security import ValidatedURL
from app.schemas.marketplace import ConnectorStatus
from app.schemas.product import ProductResolveResponse

# Standard Meesho product URL: https://www.meesho.com/<slug>/p/<alnum_id>
_MEESHO_ID_RE = re.compile(r"/p/([a-zA-Z0-9]{4,24})(?:[/?]|$)")


class MeeshoConnector(MarketplaceConnector):
    """Connector skeleton for Meesho awaiting authorized API access."""

    code = "meesho"
    name = "Meesho"
    country_code = "IN"
    currency = "INR"
    allowed_domains = ("www.meesho.com", "meesho.com", "m.meesho.com")
    integration_type = "Meesho Partner API (Pending Access)"
    notes = "URL validation and product code extraction active; live metadata disabled until official API access is approved."

    def get_status(self) -> ConnectorStatus:
        return ConnectorStatus.PENDING_ACCESS

    def extract_product_id(self, validated_url: ValidatedURL) -> Optional[str]:
        match = _MEESHO_ID_RE.search(validated_url.path)
        return match.group(1) if match else None

    async def resolve_product(
        self,
        validated_url: ValidatedURL,
        client: Optional[httpx.AsyncClient] = None,
    ) -> ProductResolveResponse:
        product_id = self.extract_product_id(validated_url)
        return self.build_unavailable_response(
            validated_url=validated_url,
            external_product_id=product_id,
            status_code="pending_access",
            message=(
                "Meesho URL validated"
                + (f" (Product ID: {product_id})" if product_id else "")
                + ", but live product retrieval is unavailable pending official Meesho partner API access."
            ),
            provider_name=self.integration_type,
            notes="BuySure does not scrape Meesho storefront pages.",
        )
