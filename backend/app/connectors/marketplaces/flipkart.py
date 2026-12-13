"""Flipkart Affiliate Product API v1.0 connector."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs

import httpx

from app.connectors.base import MarketplaceConnector, utcnow
from app.core.config import Settings, get_settings
from app.core.security import URLValidationError, ValidatedURL, create_safe_api_client
from app.schemas.marketplace import ConnectorStatus
from app.schemas.product import (
    DataSourceType,
    NormalizedPrice,
    NormalizedProduct,
    ProductResolveResponse,
    ProvenanceMetadata,
)

_PID_RE = re.compile(r"^[A-Z0-9]{8,32}$")
_ITM_RE = re.compile(r"/p/(itm[a-zA-Z0-9]+)")


def _to_decimal(value: Any) -> Optional[Decimal]:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _to_float(value: Any) -> Optional[float]:
    if value is None or value == "":
        return None
    if isinstance(value, str):
        value = value.strip().rstrip("%").strip()
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _upgrade_image_url(url: str) -> str:
    """Upgrade known Flipkart CDN http URLs to https without touching other URLs."""
    if url.startswith("http://img.fkcdn.com/") or url.startswith("http://rukminim"):
        return "https://" + url[len("http://") :]
    return url


class FlipkartConnector(MarketplaceConnector):
    """Authorized Flipkart Affiliate API connector (product lookup by PID)."""

    code = "flipkart"
    name = "Flipkart"
    country_code = "IN"
    currency = "INR"
    allowed_domains = ("www.flipkart.com", "flipkart.com", "m.flipkart.com", "dl.flipkart.com")
    integration_type = "Flipkart Affiliate API v1.0"
    notes = "Live catalog lookup via affiliate-api.flipkart.net when FLIPKART_AFFILIATE_ID and FLIPKART_AFFILIATE_TOKEN are configured."

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings

    @property
    def settings(self) -> Settings:
        return self._settings or get_settings()

    def get_status(self) -> ConnectorStatus:
        return ConnectorStatus.LIVE if self.settings.flipkart_configured else ConnectorStatus.CREDENTIALS_REQUIRED

    def extract_product_id(self, validated_url: ValidatedURL) -> Optional[str]:
        """Extract Flipkart PID from ?pid=... query parameter if present and well-formed."""
        query_params = parse_qs(validated_url.query)
        pid_values = query_params.get("pid")
        if pid_values:
            candidate = pid_values[0].strip().upper()
            if _PID_RE.match(candidate):
                return candidate
        return None

    def _extract_item_slug(self, validated_url: ValidatedURL) -> Optional[str]:
        match = _ITM_RE.search(validated_url.path)
        return match.group(1) if match else None

    async def resolve_product(
        self,
        validated_url: ValidatedURL,
        client: Optional[httpx.AsyncClient] = None,
    ) -> ProductResolveResponse:
        pid = self.extract_product_id(validated_url)
        item_slug = self._extract_item_slug(validated_url)

        if not pid:
            hint = (
                f" Found item slug '{item_slug}', but Flipkart Affiliate Product API requires the 'pid' query parameter (e.g. ?pid=MOB...)."
                if item_slug
                else " Provide a Flipkart product URL containing the '?pid=' query parameter."
            )
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=item_slug,
                status_code="missing_product_id",
                message=f"Could not extract a Flipkart Product ID (pid) from the URL.{hint}",
                provider_name=self.integration_type,
                notes="No outbound request was sent.",
            )

        if not self.settings.flipkart_configured:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=pid,
                status_code="credentials_required",
                message=(
                    "Flipkart URL validated and Product ID extracted, but Flipkart Affiliate API credentials "
                    "(FLIPKART_AFFILIATE_ID, FLIPKART_AFFILIATE_TOKEN) are not configured on the backend."
                ),
                provider_name=self.integration_type,
                notes="Configure backend .env credentials to enable live Flipkart catalog lookup.",
            )

        headers = {
            "Fk-Affiliate-Id": self.settings.flipkart_affiliate_id.strip(),
            "Fk-Affiliate-Token": self.settings.flipkart_affiliate_token.strip(),
        }

        try:
            if client is not None:
                response = await client.get(
                    "/affiliate/1.0/product.json",
                    params={"id": pid},
                    headers=headers,
                )
            else:
                async with create_safe_api_client(
                    self.settings.flipkart_api_base_url,
                    timeout_seconds=self.settings.request_timeout_seconds,
                ) as safe_client:
                    response = await safe_client.get(
                        "/affiliate/1.0/product.json",
                        params={"id": pid},
                        headers=headers,
                    )
        except URLValidationError:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=pid,
                status_code="upstream_configuration_error",
                message="Flipkart Affiliate API base URL configuration is invalid.",
                provider_name=self.integration_type,
            )
        except httpx.TimeoutException:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=pid,
                status_code="upstream_timeout",
                message="Flipkart Affiliate API request timed out.",
                provider_name=self.integration_type,
            )
        except httpx.HTTPError:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=pid,
                status_code="upstream_connection_error",
                message="Unable to reach Flipkart Affiliate API.",
                provider_name=self.integration_type,
            )

        if response.status_code in (401, 403):
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=pid,
                status_code="upstream_unauthorized",
                message="Flipkart Affiliate API rejected the configured credentials (HTTP 401/403).",
                provider_name=self.integration_type,
            )

        if response.status_code == 404:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=pid,
                status_code="product_not_found",
                message=f"Flipkart Affiliate API returned HTTP 404 for Product ID '{pid}'.",
                provider_name=self.integration_type,
            )

        if response.status_code == 429:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=pid,
                status_code="rate_limited",
                message="Flipkart Affiliate API rate limit exceeded. Please retry later.",
                provider_name=self.integration_type,
            )

        if response.status_code >= 400:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=pid,
                status_code="upstream_error",
                message=f"Flipkart Affiliate API returned unexpected HTTP {response.status_code}.",
                provider_name=self.integration_type,
            )

        try:
            payload = response.json()
        except ValueError:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=pid,
                status_code="invalid_upstream_response",
                message="Flipkart Affiliate API returned non-JSON content.",
                provider_name=self.integration_type,
            )

        normalized = self._parse_flipkart_payload(payload, pid, validated_url.normalized_url)
        if normalized is None:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=pid,
                status_code="product_not_found",
                message=f"Flipkart Affiliate API response did not contain product data for '{pid}'.",
                provider_name=self.integration_type,
            )

        return ProductResolveResponse(
            resolved=True,
            status_code="resolved_live",
            message="Resolved live product metadata from Flipkart Affiliate API.",
            marketplace_code=self.code,
            marketplace_name=self.name,
            external_product_id=normalized.external_product_id,
            normalized_url=validated_url.normalized_url,
            product=normalized,
            provenance=ProvenanceMetadata(
                data_source=DataSourceType.LIVE_API,
                connector_status=ConnectorStatus.LIVE,
                retrieved_at=utcnow(),
                provider_name=self.integration_type,
                notes="Direct response from Flipkart Affiliate API.",
            ),
        )

    def _parse_flipkart_payload(
        self,
        payload: Dict[str, Any],
        fallback_pid: str,
        normalized_url: str,
    ) -> Optional[NormalizedProduct]:
        """Map Flipkart Affiliate JSON (`productBaseInfoV1`) to NormalizedProduct."""
        entry: Dict[str, Any] = payload
        product_info_list = payload.get("productInfoList")
        if isinstance(product_info_list, list):
            if not product_info_list:
                return None
            entry = product_info_list[0] if isinstance(product_info_list[0], dict) else {}

        base_info = entry.get("productBaseInfoV1")
        if not isinstance(base_info, dict) or not base_info:
            return None

        has_any_core_field = any(
            base_info.get(k) is not None
            for k in (
                "title",
                "productId",
                "flipkartSellingPrice",
                "flipkartSpecialPrice",
                "maximumRetailPrice",
            )
        )
        if not has_any_core_field:
            return None

        category_info = entry.get("categorySpecificInfoV1") or {}

        image_urls_map = base_info.get("imageUrls") or {}
        image_urls: List[str] = []
        if isinstance(image_urls_map, dict):
            for key in ("400x400", "800x800", "200x200", "default"):
                candidate = image_urls_map.get(key)
                if isinstance(candidate, str) and candidate.strip():
                    upgraded = _upgrade_image_url(candidate.strip())
                    if upgraded not in image_urls:
                        image_urls.append(upgraded)

        selling_obj = base_info.get("flipkartSellingPrice") or {}
        special_obj = base_info.get("flipkartSpecialPrice") or {}
        mrp_obj = base_info.get("maximumRetailPrice") or {}

        currency = (
            selling_obj.get("currency")
            or special_obj.get("currency")
            or mrp_obj.get("currency")
            or self.currency
        )

        price = NormalizedPrice(
            currency=str(currency),
            selling_price=_to_decimal(selling_obj.get("amount")),
            special_price=_to_decimal(special_obj.get("amount")),
            mrp=_to_decimal(mrp_obj.get("amount")),
            discount_percentage=_to_float(base_info.get("discountPercentage")),
        )

        raw_specs = category_info.get("keySpecs") if isinstance(category_info, dict) else []
        key_specs = [str(s) for s in raw_specs] if isinstance(raw_specs, list) else []

        raw_offers = base_info.get("offers")
        offers = [str(o) for o in raw_offers] if isinstance(raw_offers, list) else []

        product_id = str(base_info.get("productId") or fallback_pid).upper()

        return NormalizedProduct(
            marketplace_code=self.code,
            marketplace_name=self.name,
            external_product_id=product_id,
            canonical_url=normalized_url,
            title=base_info.get("title"),
            brand=base_info.get("productBrand"),
            description=base_info.get("productDescription"),
            category_path=base_info.get("categoryPath"),
            image_urls=image_urls,
            key_specs=key_specs,
            offers=offers,
            price=price,
            in_stock=base_info.get("inStock"),
            cod_available=base_info.get("codAvailable"),
        )
