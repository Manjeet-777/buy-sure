"""Amazon India connector prepared for the Amazon Creators API (OAuth 2.0 + Offers V2)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import httpx

from app.connectors.base import MarketplaceConnector
from app.core.config import Settings, get_settings
from app.core.security import ValidatedURL
from app.schemas.marketplace import ConnectorStatus
from app.schemas.product import ProductResolveResponse

# Standard 10-character Amazon ASIN patterns in canonical product paths
_ASIN_PATTERNS = (
    re.compile(r"/(?:dp|gp/product|gp/aw/d)/([A-Z0-9]{10})(?:[/?]|$)", re.IGNORECASE),
    re.compile(r"/product/([A-Z0-9]{10})(?:[/?]|$)", re.IGNORECASE),
)

# Standard Creators API Offers V2 / ItemInfo resources (lowerCamelCase)
CREATORS_API_DEFAULT_RESOURCES: tuple[str, ...] = (
    "images.primary.large",
    "itemInfo.title",
    "itemInfo.byLineInfo",
    "itemInfo.features",
    "offersV2.listings.price",
    "offersV2.listings.availability",
)


@dataclass(frozen=True)
class CreatorsAPIConfig:
    """Configuration contract for Amazon Creators API (replaces legacy PA-API 5.0 SigV4)."""

    credential_id: str
    credential_secret: str
    credential_version: str
    partner_tag: str
    marketplace_host: str = "www.amazon.in"


class AmazonIndiaConnector(MarketplaceConnector):
    """
    Amazon India connector prepared for Amazon's current authorized Creators API.

    Amazon migrated from legacy PA-API 5.0 (AWS SigV4) to Creators API using
    OAuth 2.0 Client Credentials, lowerCamelCase payloads, and Offers V2.
    Live calls remain gated until Associates Central Creators API credentials
    and verified regional OAuth/catalog endpoints are configured.
    """

    code = "amazon_in"
    name = "Amazon India"
    country_code = "IN"
    currency = "INR"
    # Shortener domains (amzn.to, amzn.in) are intentionally excluded to avoid redirect-based SSRF.
    allowed_domains = ("www.amazon.in", "amazon.in", "m.amazon.in")
    integration_type = "Amazon Creators API (OAuth 2.0, Prepared)"
    notes = (
        "Prepared for Amazon Creators API (OAuth 2.0 Client Credentials + Offers V2). "
        "Requires Amazon.in Associates eligibility and Creators API credentials."
    )

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings

    @property
    def settings(self) -> Settings:
        return self._settings or get_settings()

    def get_status(self) -> ConnectorStatus:
        return ConnectorStatus.CREDENTIALS_REQUIRED

    def extract_product_id(self, validated_url: ValidatedURL) -> Optional[str]:
        """Extract 10-character Amazon ASIN from /dp/<ASIN> or /gp/product/<ASIN> paths."""
        for pattern in _ASIN_PATTERNS:
            match = pattern.search(validated_url.path)
            if match:
                return match.group(1).upper()
        return None

    def build_creators_get_items_payload(
        self,
        asin: str,
        resources: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Build lowerCamelCase request body compatible with Amazon Creators API Catalog GetItems."""
        return {
            "itemIds": [asin.upper()],
            "itemIdType": "ASIN",
            "partnerTag": self.settings.amazon_partner_tag.strip(),
            "marketplace": self.settings.amazon_marketplace_host,
            "resources": resources or list(CREATORS_API_DEFAULT_RESOURCES),
        }

    async def resolve_product(
        self,
        validated_url: ValidatedURL,
        client: Optional[httpx.AsyncClient] = None,
    ) -> ProductResolveResponse:
        asin = self.extract_product_id(validated_url)

        if not asin:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=None,
                status_code="missing_product_id",
                message="Could not extract a 10-character Amazon ASIN from the URL path (expected /dp/<ASIN> or /gp/product/<ASIN>).",
                provider_name=self.integration_type,
            )

        if not self.settings.amazon_configured:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=asin,
                status_code="credentials_required",
                message=(
                    f"Amazon India URL validated (ASIN: {asin}), but Amazon Creators API credentials "
                    "(AMAZON_CREDENTIAL_ID, AMAZON_CREDENTIAL_SECRET, AMAZON_CREDENTIAL_VERSION, AMAZON_PARTNER_TAG) "
                    "are not configured."
                ),
                provider_name=self.integration_type,
                notes="Legacy PA-API 5.0 is deprecated in favor of Amazon Creators API OAuth 2.0.",
            )

        # Even if credential strings are populated, live OAuth token + regional endpoint wiring
        # awaits verified Associates Central Creators API onboarding in Milestone 2.
        return self.build_unavailable_response(
            validated_url=validated_url,
            external_product_id=asin,
            status_code="creators_api_onboarding_pending",
            message=(
                f"Amazon India ASIN '{asin}' extracted and Creators API payload contract prepared, "
                "but live OAuth 2.0 token exchange requires verified Amazon Associates Central onboarding."
            ),
            provider_name=self.integration_type,
            notes="Connector prepared without scraping or unverified endpoints.",
        )
