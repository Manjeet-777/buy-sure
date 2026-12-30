"""Amazon India connector using the official Amazon Creators API (OAuth 2.0 + Offers V2)."""

from __future__ import annotations

import asyncio
import re
import time
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx
from pydantic import ValidationError

from app.connectors.base import MarketplaceConnector, utcnow
from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.core.rate_limit import outbound_rate_limiter
from app.core.security import (
    URLValidationError,
    ValidatedURL,
    validate_api_base_url,
    validate_image_url,
)
from app.schemas.marketplace import ConnectorStatus
from app.schemas.product import (
    MAX_PRICE_AMOUNT,
    PRICE_QUANT,
    DataSourceType,
    NormalizedPrice,
    NormalizedProduct,
    ProductResolveResponse,
    ProvenanceMetadata,
)

logger = get_logger("connectors.amazon_in")

_ASIN_PATTERNS = (
    re.compile(r"/(?:dp|gp/product|gp/aw/d)/([A-Z0-9]{10})(?:[/?]|$)", re.IGNORECASE),
    re.compile(r"/product/([A-Z0-9]{10})(?:[/?]|$)", re.IGNORECASE),
)

CREATORS_API_DEFAULT_RESOURCES: tuple[str, ...] = (
    "images.primary.large",
    "itemInfo.title",
    "itemInfo.byLineInfo",
    "itemInfo.features",
    "itemInfo.classifications",
    "offersV2.listings.price",
    "offersV2.listings.availability",
)

AMAZON_ANALYSIS_GATE_MESSAGE = (
    "Amazon Product Advertising / Creators API content licence restricts aggregation, "
    "review analysis, and automated recommendation scoring without written approval "
    "(AMAZON_ANALYSIS_APPROVED=false)."
)


def _to_decimal(value: Any) -> Optional[Decimal]:
    if value is None or isinstance(value, bool) or value == "":
        return None
    try:
        parsed = Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError):
        return None
    if not parsed.is_finite() or parsed <= 0 or parsed > MAX_PRICE_AMOUNT:
        return None
    return parsed.quantize(PRICE_QUANT, rounding=ROUND_HALF_UP)


def _to_optional_str(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    return stripped if stripped else None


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
    Amazon India connector implementing Amazon's official Creators API (OAuth 2.0 + Offers V2).

    Replaces deprecated PA-API 5.0. Live calls remain gated behind `AMAZON_ENABLED=true`
    and valid Associates Central Creators API credentials.
    Analysis/aggregation remains separately gated behind `AMAZON_ANALYSIS_APPROVED=true`.
    """

    code = "amazon_in"
    name = "Amazon India"
    country_code = "IN"
    currency = "INR"
    allowed_domains = ("www.amazon.in", "amazon.in", "m.amazon.in", "amzn.in", "amzn.to")
    integration_type = "Amazon Creators API (OAuth 2.0)"
    notes = (
        "Uses Amazon Creators API (OAuth 2.0 Client Credentials + Offers V2). "
        "Requires AMAZON_ENABLED=true, Associates eligibility, and Creators API credentials."
    )

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings
        self._token_lock = asyncio.Lock()
        self._cached_token: Optional[str] = None
        self._token_expires_at: float = 0.0

    @property
    def settings(self) -> Settings:
        return self._settings or get_settings()

    def get_status(self) -> ConnectorStatus:
        if not self.settings.amazon_configured:
            return ConnectorStatus.CREDENTIALS_REQUIRED
        if not self.settings.amazon_enabled:
            return ConnectorStatus.DISABLED
        return ConnectorStatus.LIVE

    def extract_product_id(self, validated_url: ValidatedURL) -> Optional[str]:
        """Extract 10-character Amazon ASIN from /dp/<ASIN> or /gp/product/<ASIN> paths."""
        for pattern in _ASIN_PATTERNS:
            match = pattern.search(validated_url.path)
            if match:
                return match.group(1).upper()
        return None

    def build_affiliate_url(self, detail_page_url: Optional[str], fallback_url: str) -> Optional[str]:
        """Build an Amazon India affiliate link with the configured Associates tag only."""
        tag = self.settings.effective_amazon_associate_tag
        candidate = (detail_page_url or "").strip() or fallback_url
        try:
            parts = urlsplit(candidate)
            if parts.scheme != "https" or not parts.hostname:
                parts = urlsplit(fallback_url)
            host = (parts.hostname or "").lower().rstrip(".")
            if host not in self.allowed_domains:
                return None
            query_items = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=False) if k.lower() != "tag"]
            if tag:
                query_items.append(("tag", tag))
            return urlunsplit(("https", host, parts.path or "/", urlencode(query_items), ""))
        except ValueError:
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
            "partnerTag": self.settings.effective_amazon_associate_tag,
            "marketplace": self.settings.amazon_marketplace_host,
            "resources": resources or list(CREATORS_API_DEFAULT_RESOURCES),
        }

    def clear_token_cache(self) -> None:
        self._cached_token = None
        self._token_expires_at = 0.0

    async def _get_access_token(self, client: Optional[httpx.AsyncClient] = None) -> tuple[Optional[str], Optional[str], Optional[str]]:
        """Fetch or reuse cached OAuth 2.0 Bearer token from Login with Amazon."""
        async with self._token_lock:
            now = time.monotonic()
            if self._cached_token and now < self._token_expires_at:
                return self._cached_token, None, None

            try:
                validated_token_url = validate_api_base_url(
                    self.settings.amazon_token_endpoint,
                    self.settings.trusted_api_hosts,
                )
            except URLValidationError:
                return None, "upstream_configuration_error", "Amazon OAuth token endpoint is not in TRUSTED_API_HOSTS."

            token_url = f"https://{validated_token_url.hostname}{validated_token_url.path}"
            form_data = {
                "grant_type": "client_credentials",
                "client_id": self.settings.effective_amazon_credential_id,
                "client_secret": self.settings.effective_amazon_credential_secret,
                "scope": "creatorsapi::default",
            }

            owns_client = client is None
            http_client = client or httpx.AsyncClient(
                timeout=httpx.Timeout(self.settings.request_timeout_seconds),
                follow_redirects=False,
            )
            try:
                resp = await http_client.post(
                    token_url,
                    json=form_data,
                    headers={"Content-Type": "application/json", "Accept": "application/json"},
                )
            except httpx.TimeoutException:
                return None, "upstream_timeout", "Amazon OAuth 2.0 token request timed out."
            except httpx.HTTPError:
                return None, "upstream_connection_error", "Unable to reach Amazon OAuth 2.0 token endpoint."
            finally:
                if owns_client:
                    await http_client.aclose()

            if resp.status_code in (401, 403):
                return None, "upstream_unauthorized", "Amazon Creators API credentials were rejected (HTTP 401/403)."
            if resp.status_code == 429:
                return None, "rate_limited", "Amazon OAuth token endpoint rate limit exceeded."
            if resp.status_code >= 400:
                return None, "upstream_error", f"Amazon OAuth token endpoint returned HTTP {resp.status_code}."

            try:
                data = resp.json()
            except ValueError:
                return None, "invalid_upstream_response", "Amazon OAuth token endpoint returned non-JSON content."

            access_token = data.get("access_token") if isinstance(data, dict) else None
            expires_in = data.get("expires_in", 3600) if isinstance(data, dict) else 3600
            if not isinstance(access_token, str) or not access_token.strip():
                return None, "invalid_upstream_response", "Amazon OAuth response missing access_token."

            try:
                ttl = max(60, int(expires_in) - 60)
            except (TypeError, ValueError):
                ttl = 3000

            self._cached_token = access_token.strip()
            self._token_expires_at = time.monotonic() + ttl
            return self._cached_token, None, None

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
                    "(AMAZON_CREATORS_CREDENTIAL_ID, AMAZON_CREATORS_CREDENTIAL_SECRET, "
                    "AMAZON_CREATORS_VERSION, AMAZON_ASSOCIATE_TAG) are not configured."
                ),
                provider_name=self.integration_type,
                notes="Legacy PA-API 5.0 is deprecated in favor of Amazon Creators API OAuth 2.0.",
            )

        if not self.settings.amazon_enabled:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=asin,
                status_code="connector_disabled",
                message=(
                    f"Amazon India ASIN '{asin}' validated, but the Amazon connector is disabled "
                    "(set AMAZON_ENABLED=true once Associates Central eligibility is confirmed)."
                ),
                provider_name=self.integration_type,
                notes="No outbound request was sent.",
            )

        try:
            validated_api_base = validate_api_base_url(
                self.settings.amazon_creators_api_base_url,
                self.settings.trusted_api_hosts,
            )
        except URLValidationError:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=asin,
                status_code="upstream_configuration_error",
                message="Amazon Creators API base URL is not in TRUSTED_API_HOSTS.",
                provider_name=self.integration_type,
            )

        if self.settings.rate_limit_enabled and not outbound_rate_limiter.allow(
            self.code, self.settings.outbound_rate_limit_per_minute
        ):
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=asin,
                status_code="rate_limited",
                message="Outbound Amazon Creators API throttle limit reached. Please retry later.",
                provider_name=self.integration_type,
            )

        access_token, err_code, err_msg = await self._get_access_token(client=client)
        if not access_token:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=asin,
                status_code=err_code or "upstream_unauthorized",
                message=err_msg or "Failed to obtain Amazon Creators API OAuth 2.0 token.",
                provider_name=self.integration_type,
            )

        endpoint = f"https://{validated_api_base.hostname}/catalog/v1/getItems"
        headers = {
            "Authorization": f"Bearer {access_token}",
            "x-marketplace": self.settings.amazon_marketplace_host,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        payload = self.build_creators_get_items_payload(asin)
        started = time.monotonic()

        owns_client = client is None
        http_client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(self.settings.request_timeout_seconds),
            follow_redirects=False,
        )
        try:
            resp = await http_client.post(endpoint, json=payload, headers=headers)
        except httpx.TimeoutException:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=asin,
                status_code="upstream_timeout",
                message="Amazon Creators API request timed out.",
                provider_name=self.integration_type,
            )
        except httpx.HTTPError:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=asin,
                status_code="upstream_connection_error",
                message="Unable to reach Amazon Creators API.",
                provider_name=self.integration_type,
            )
        finally:
            if owns_client:
                await http_client.aclose()

        duration_ms = round((time.monotonic() - started) * 1000, 2)
        logger.info(
            "Amazon Creators API response received",
            extra={
                "extra_fields": {
                    "marketplace": self.code,
                    "product_id": asin,
                    "upstream_status": resp.status_code,
                    "duration_ms": duration_ms,
                }
            },
        )

        if resp.status_code in (401, 403):
            self.clear_token_cache()
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=asin,
                status_code="upstream_unauthorized",
                message="Amazon Creators API denied access (HTTP 401/403). Check eligibility and credentials.",
                provider_name=self.integration_type,
            )
        if resp.status_code == 429:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=asin,
                status_code="rate_limited",
                message="Amazon Creators API rate limit exceeded. Please retry later.",
                provider_name=self.integration_type,
            )
        if resp.status_code == 404:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=asin,
                status_code="product_not_found",
                message=f"Amazon product '{asin}' was not found.",
                provider_name=self.integration_type,
            )
        if resp.status_code >= 400:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=asin,
                status_code="upstream_error",
                message=f"Amazon Creators API returned HTTP {resp.status_code}.",
                provider_name=self.integration_type,
            )

        try:
            body = resp.json()
        except ValueError:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=asin,
                status_code="invalid_upstream_response",
                message="Amazon Creators API returned non-JSON content.",
                provider_name=self.integration_type,
            )

        normalized, parse_err = self._parse_creators_response(body, asin, validated_url.normalized_url)
        if parse_err:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=asin,
                status_code="invalid_upstream_response",
                message=parse_err,
                provider_name=self.integration_type,
            )
        if normalized is None:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=asin,
                status_code="product_not_found",
                message=f"Amazon Creators API did not return item data for ASIN '{asin}'.",
                provider_name=self.integration_type,
            )

        gated_reason = None if self.settings.amazon_analysis_approved else AMAZON_ANALYSIS_GATE_MESSAGE
        return ProductResolveResponse(
            resolved=True,
            status_code="resolved_live",
            message="Resolved live product metadata from Amazon Creators API.",
            marketplace_code=self.code,
            marketplace_name=self.name,
            external_product_id=normalized.external_product_id,
            normalized_url=validated_url.normalized_url,
            analysis_gated_reason=gated_reason,
            product=normalized,
            provenance=ProvenanceMetadata(
                data_source=DataSourceType.LIVE_API,
                connector_status=ConnectorStatus.LIVE,
                retrieved_at=utcnow(),
                provider_name=self.integration_type,
                notes="Direct response from Amazon Creators API." + (f" {gated_reason}" if gated_reason else ""),
            ),
        )

    def _parse_creators_response(
        self,
        body: Any,
        requested_asin: str,
        normalized_url: str,
    ) -> tuple[Optional[NormalizedProduct], Optional[str]]:
        if not isinstance(body, dict):
            return None, "Amazon Creators API returned a non-object JSON payload."

        items_result = body.get("itemsResult")
        if not isinstance(items_result, dict):
            return None, None

        items = items_result.get("items")
        if not isinstance(items, list):
            return None, "Amazon Creators API returned a malformed 'itemsResult.items' field."
        if not items:
            return None, None

        item = items[0]
        if not isinstance(item, dict):
            return None, "Amazon Creators API returned a non-object item entry."

        returned_asin = _to_optional_str(item.get("asin"))
        if returned_asin and returned_asin.upper() != requested_asin.upper():
            return None, f"Amazon Creators API returned mismatched ASIN '{returned_asin.upper()}' for requested '{requested_asin.upper()}'."

        item_info = item.get("itemInfo") if isinstance(item.get("itemInfo"), dict) else {}
        title_obj = item_info.get("title") if isinstance(item_info.get("title"), dict) else {}
        byline_obj = item_info.get("byLineInfo") if isinstance(item_info.get("byLineInfo"), dict) else {}
        brand_obj = byline_obj.get("brand") if isinstance(byline_obj.get("brand"), dict) else {}
        features_obj = item_info.get("features") if isinstance(item_info.get("features"), dict) else {}
        class_obj = item_info.get("classifications") if isinstance(item_info.get("classifications"), dict) else {}
        prod_group_obj = class_obj.get("productGroup") if isinstance(class_obj.get("productGroup"), dict) else {}

        images_obj = item.get("images") if isinstance(item.get("images"), dict) else {}
        primary_img = images_obj.get("primary") if isinstance(images_obj.get("primary"), dict) else {}
        large_img = primary_img.get("large") if isinstance(primary_img.get("large"), dict) else {}
        image_urls: List[str] = []
        raw_img_url = _to_optional_str(large_img.get("url"))
        if raw_img_url:
            validated_img = validate_image_url(raw_img_url, self.settings.trusted_image_cdn_hosts)
            if validated_img:
                image_urls.append(validated_img)

        raw_features = features_obj.get("displayValues")
        key_specs = [f.strip() for f in raw_features if isinstance(f, str) and f.strip()] if isinstance(raw_features, list) else []

        # Parse Offers V2 pricing & availability
        offers_v2 = item.get("offersV2") if isinstance(item.get("offersV2"), dict) else {}
        listings = offers_v2.get("listings") if isinstance(offers_v2.get("listings"), list) else []
        first_listing = listings[0] if listings and isinstance(listings[0], dict) else {}
        price_obj = first_listing.get("price") if isinstance(first_listing.get("price"), dict) else {}
        money_obj = price_obj.get("money") if isinstance(price_obj.get("money"), dict) else {}
        saving_basis = price_obj.get("savingBasis") if isinstance(price_obj.get("savingBasis"), dict) else {}
        saving_money = saving_basis.get("money") if isinstance(saving_basis.get("money"), dict) else {}
        availability = first_listing.get("availability") if isinstance(first_listing.get("availability"), dict) else {}

        selling_price = _to_decimal(money_obj.get("amount"))
        mrp = _to_decimal(saving_money.get("amount"))
        currency = _to_optional_str(money_obj.get("currency")) or _to_optional_str(saving_money.get("currency")) or self.currency

        price: Optional[NormalizedPrice] = None
        if selling_price is not None or mrp is not None:
            try:
                price = NormalizedPrice(currency=currency, selling_price=selling_price, mrp=mrp)
            except ValidationError:
                return None, "Amazon Creators API returned invalid pricing values."

        avail_type = _to_optional_str(availability.get("type"))
        in_stock: Optional[bool] = None
        if avail_type:
            lowered = avail_type.lower()
            if "in_stock" in lowered or "now" in lowered:
                in_stock = True
            elif "out_of_stock" in lowered or "unavailable" in lowered:
                in_stock = False

        detail_url = _to_optional_str(item.get("detailPageURL"))
        affiliate_url = self.build_affiliate_url(detail_url, normalized_url)

        try:
            normalized = NormalizedProduct(
                marketplace_code=self.code,
                marketplace_name=self.name,
                external_product_id=(returned_asin or requested_asin).upper(),
                canonical_url=normalized_url,
                affiliate_url=affiliate_url,
                title=_to_optional_str(title_obj.get("displayValue")),
                brand=_to_optional_str(brand_obj.get("displayValue")),
                category_path=_to_optional_str(prod_group_obj.get("displayValue")),
                image_urls=image_urls,
                key_specs=key_specs,
                price=price,
                in_stock=in_stock,
            )
        except ValidationError:
            return None, "Amazon Creators API returned product metadata that failed schema validation."

        return normalized, None
