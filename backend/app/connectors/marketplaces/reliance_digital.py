"""Reliance Digital connector skeleton (pending authorized Reliance Retail partner API access)."""

from __future__ import annotations

import re
from typing import Optional

import httpx

from app.connectors.base import MarketplaceConnector
from app.core.security import ValidatedURL
from app.schemas.marketplace import ConnectorStatus
from app.schemas.product import ProductResolveResponse

# Standard Reliance Digital product URL: https://www.reliancedigital.in/<slug>/p/<numeric_id>
_RELIANCE_ID_RE = re.compile(r"/p/(\d{5,16})(?:[/?]|$)")


class RelianceDigitalConnector(MarketplaceConnector):
    """Connector skeleton for Reliance Digital awaiting authorized partner API access."""

    code = "reliance_digital"
    name = "Reliance Digital"
    country_code = "IN"
    currency = "INR"
    allowed_domains = ("www.reliancedigital.in", "reliancedigital.in")
    integration_type = "Reliance Digital Partner API (Pending Access)"
    notes = "URL validation and article ID extraction active; live metadata disabled until official partner API access is approved."

    def get_status(self) -> ConnectorStatus:
        return ConnectorStatus.PENDING_ACCESS

    def extract_product_id(self, validated_url: ValidatedURL) -> Optional[str]:
        match = _RELIANCE_ID_RE.search(validated_url.path)
        return match.group(1) if match else None

    async def resolve_product(
        self,
        validated_url: ValidatedURL,
        client: Optional[httpx.AsyncClient] = None,
    ) -> ProductResolveResponse:
        article_id = self.extract_product_id(validated_url)
        return self.build_unavailable_response(
            validated_url=validated_url,
            external_product_id=article_id,
            status_code="pending_access",
            message=(
                "Reliance Digital URL validated"
                + (f" (Article ID: {article_id})" if article_id else "")
                + ", but live product retrieval is unavailable pending official Reliance Digital partner API access."
            ),
            provider_name=self.integration_type,
            notes="BuySure does not scrape Reliance Digital storefront pages.",
        )
