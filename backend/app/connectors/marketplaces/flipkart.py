"""Flipkart Affiliate Product API v1.0 connector."""

from __future__ import annotations

import asyncio
import re
import time
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, parse_qsl, urlencode, urlsplit, urlunsplit

import httpx
from pydantic import ValidationError

from app.connectors.base import MarketplaceConnector, utcnow
from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.core.rate_limit import outbound_rate_limiter
from app.core.security import (
    URLValidationError,
    ValidatedURL,
    create_safe_api_client,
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

_PID_RE = re.compile(r"^[A-Z0-9]{8,32}$")
_ITM_RE = re.compile(r"/p/(itm[a-zA-Z0-9]+)")
logger = get_logger("connectors.flipkart")


@dataclass(frozen=True)
class _FlipkartParseResult:
    product: Optional[NormalizedProduct] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None


def _to_optional_str(value: Any) -> Optional[str]:
    """Return stripped non-empty string, or None for non-string / blank values."""
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    return stripped if stripped else None


def _to_optional_bool(value: Any) -> Optional[bool]:
    """Return bool only for genuine booleans or explicit 'true'/'false' strings."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered == "true":
            return True
        if lowered == "false":
            return False
    return None


def _to_decimal(value: Any) -> Optional[Decimal]:
    """Parse finite positive price Decimal quantized to 2 decimal places."""
    if value is None or isinstance(value, bool) or value == "":
        return None
    try:
        parsed = Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError):
        return None
    if not parsed.is_finite() or parsed <= 0 or parsed > MAX_PRICE_AMOUNT:
        return None
    return parsed.quantize(PRICE_QUANT, rounding=ROUND_HALF_UP)


def _to_float(value: Any) -> Optional[float]:
    """Parse finite percentage in [0, 100], returning None for invalid inputs."""
    if value is None or isinstance(value, bool) or value == "":
        return None
    if isinstance(value, str):
        value = value.strip().rstrip("%").strip()
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    if parsed != parsed or parsed in (float("inf"), float("-inf")):
        return None
    if parsed < 0 or parsed > 100:
        return None
    return parsed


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
    allowed_domains = ("www.flipkart.com", "1.www.flipkart.com", "flipkart.com", "m.flipkart.com", "dl.flipkart.com", "fkrt.it")
    integration_type = "Flipkart Affiliate API v1.0"
    notes = "Live catalog lookup via affiliate-api.flipkart.net when FLIPKART_ENABLED=true and credentials are configured."

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings

    @property
    def settings(self) -> Settings:
        return self._settings or get_settings()

    def get_status(self) -> ConnectorStatus:
        if not self.settings.flipkart_configured:
            return ConnectorStatus.CREDENTIALS_REQUIRED
        if not self.settings.flipkart_enabled:
            return ConnectorStatus.DISABLED
        return ConnectorStatus.LIVE

    def build_affiliate_url(self, api_product_url: Optional[str], fallback_url: str) -> Optional[str]:
        """Build a safe Flipkart affiliate link using only the tracking ID (never the secret token)."""
        affid = self.settings.flipkart_affiliate_id.strip()
        candidate = (api_product_url or "").strip() or fallback_url
        try:
            parts = urlsplit(candidate)
            if parts.scheme != "https" or not parts.hostname:
                parts = urlsplit(fallback_url)
            if not parts.hostname or parts.hostname.lower().rstrip(".") not in self.allowed_domains:
                return None
            query_items = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=False) if k.lower() != "affid"]
            if affid:
                query_items.append(("affid", affid))
            return urlunsplit(("https", parts.hostname.lower().rstrip("."), parts.path or "/", urlencode(query_items), ""))
        except ValueError:
            return None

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
                notes="Configure backend .env credentials and set FLIPKART_ENABLED=true to enable live lookup.",
            )

        if not self.settings.flipkart_enabled:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=pid,
                status_code="connector_disabled",
                message=(
                    "Flipkart URL validated and Product ID extracted, but the Flipkart connector is disabled "
                    "(set FLIPKART_ENABLED=true after verifying affiliate program permissions)."
                ),
                provider_name=self.integration_type,
                notes="No outbound request was sent.",
            )

        try:
            validated_api_base = validate_api_base_url(
                self.settings.flipkart_api_base_url,
                self.settings.trusted_api_hosts,
            )
        except URLValidationError:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=pid,
                status_code="upstream_configuration_error",
                message="Flipkart Affiliate API base URL configuration is invalid or untrusted.",
                provider_name=self.integration_type,
            )

        if self.settings.rate_limit_enabled and not outbound_rate_limiter.allow(
            self.code, self.settings.outbound_rate_limit_per_minute
        ):
            logger.warning(
                "Outbound marketplace rate limit triggered",
                extra={"extra_fields": {"marketplace": self.code, "product_id": pid, "status_code": "rate_limited"}},
            )
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=pid,
                status_code="rate_limited",
                message="Outbound Flipkart API throttle limit reached. Please retry later.",
                provider_name=self.integration_type,
            )

        headers = {
            "Fk-Affiliate-Id": self.settings.flipkart_affiliate_id.strip(),
            "Fk-Affiliate-Token": self.settings.flipkart_affiliate_token.strip(),
        }
        target_endpoint = f"https://{validated_api_base.hostname}/affiliate/1.0/product.json"
        started = time.monotonic()

        max_attempts = 3
        response: Optional[httpx.Response] = None
        last_exc: Optional[Exception] = None

        for attempt in range(1, max_attempts + 1):
            try:
                if client is not None:
                    response = await client.get(
                        target_endpoint,
                        params={"id": pid},
                        headers=headers,
                    )
                else:
                    async with create_safe_api_client(
                        self.settings.flipkart_api_base_url,
                        timeout_seconds=self.settings.request_timeout_seconds,
                        trusted_hosts=self.settings.trusted_api_hosts,
                    ) as safe_client:
                        response = await safe_client.get(
                            "/affiliate/1.0/product.json",
                            params={"id": pid},
                            headers=headers,
                        )
                if response.status_code in (502, 503, 504) and attempt < max_attempts:
                    await asyncio.sleep(0.05 * attempt)
                    continue
                break
            except URLValidationError:
                return self.build_unavailable_response(
                    validated_url=validated_url,
                    external_product_id=pid,
                    status_code="upstream_configuration_error",
                    message="Flipkart Affiliate API base URL configuration is invalid.",
                    provider_name=self.integration_type,
                )
            except (httpx.TimeoutException, httpx.ConnectError) as exc:
                last_exc = exc
                if attempt < max_attempts:
                    await asyncio.sleep(0.05 * attempt)
                    continue
            except httpx.HTTPError as exc:
                last_exc = exc
                break

        if response is None:
            duration_ms = round((time.monotonic() - started) * 1000, 2)
            is_timeout = isinstance(last_exc, httpx.TimeoutException)
            err_code = "upstream_timeout" if is_timeout else "upstream_connection_error"
            err_msg = (
                "Flipkart Affiliate API request timed out."
                if is_timeout
                else "Unable to reach Flipkart Affiliate API."
            )
            logger.warning(
                "Upstream API request failed",
                extra={
                    "extra_fields": {
                        "marketplace": self.code,
                        "product_id": pid,
                        "status_code": err_code,
                        "duration_ms": duration_ms,
                    }
                },
            )
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=pid,
                status_code=err_code,
                message=err_msg,
                provider_name=self.integration_type,
            )

        duration_ms = round((time.monotonic() - started) * 1000, 2)
        logger.info(
            "Upstream API response received",
            extra={
                "extra_fields": {
                    "marketplace": self.code,
                    "product_id": pid,
                    "upstream_status": response.status_code,
                    "duration_ms": duration_ms,
                }
            },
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

        parse_result = self._parse_flipkart_payload_safe(payload, pid, validated_url.normalized_url)
        if parse_result.error_code is not None:
            return self.build_unavailable_response(
                validated_url=validated_url,
                external_product_id=pid,
                status_code=parse_result.error_code,
                message=parse_result.error_message or "Flipkart Affiliate API returned an invalid response.",
                provider_name=self.integration_type,
            )

        normalized = parse_result.product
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

    def _parse_flipkart_payload_safe(
        self,
        payload: Any,
        requested_pid: str,
        normalized_url: str,
    ) -> _FlipkartParseResult:
        """Validate upstream structure, verify product ID match, and normalize fields safely."""
        if not isinstance(payload, dict):
            return _FlipkartParseResult(
                error_code="invalid_upstream_response",
                error_message="Flipkart Affiliate API returned a non-object JSON payload.",
            )

        entry: Dict[str, Any] = payload
        if "productInfoList" in payload:
            product_info_list = payload.get("productInfoList")
            if not isinstance(product_info_list, list):
                return _FlipkartParseResult(
                    error_code="invalid_upstream_response",
                    error_message="Flipkart Affiliate API returned a malformed 'productInfoList' field.",
                )
            if not product_info_list:
                return _FlipkartParseResult()
            if not isinstance(product_info_list[0], dict):
                return _FlipkartParseResult(
                    error_code="invalid_upstream_response",
                    error_message="Flipkart Affiliate API returned a non-object item in 'productInfoList'.",
                )
            entry = product_info_list[0]

        if "productBaseInfoV1" not in entry or entry.get("productBaseInfoV1") is None:
            return _FlipkartParseResult()

        base_info = entry.get("productBaseInfoV1")
        if not isinstance(base_info, dict):
            return _FlipkartParseResult(
                error_code="invalid_upstream_response",
                error_message="Flipkart Affiliate API returned a malformed 'productBaseInfoV1' object.",
            )

        if not base_info:
            return _FlipkartParseResult()

        # Verify upstream product ID matches the requested PID (C4)
        raw_returned_id = base_info.get("productId")
        if raw_returned_id is not None:
            returned_id = _to_optional_str(raw_returned_id)
            if returned_id is None:
                return _FlipkartParseResult(
                    error_code="invalid_upstream_response",
                    error_message="Flipkart Affiliate API returned a non-string Product ID.",
                )
            if returned_id.upper() != requested_pid.upper():
                return _FlipkartParseResult(
                    error_code="invalid_upstream_response",
                    error_message=(
                        f"Flipkart Affiliate API returned mismatched Product ID '{returned_id.upper()}' "
                        f"for requested '{requested_pid.upper()}'."
                    ),
                )
            product_id = returned_id.upper()
        else:
            product_id = requested_pid.upper()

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
            return _FlipkartParseResult()

        raw_category_info = entry.get("categorySpecificInfoV1")
        category_info = raw_category_info if isinstance(raw_category_info, dict) else {}

        image_urls_map = base_info.get("imageUrls")
        image_urls: List[str] = []
        if isinstance(image_urls_map, dict):
            for key in ("400x400", "800x800", "200x200", "default"):
                candidate = _to_optional_str(image_urls_map.get(key))
                if candidate:
                    validated_img = validate_image_url(candidate, self.settings.trusted_image_cdn_hosts)
                    if validated_img and validated_img not in image_urls:
                        image_urls.append(validated_img)

        selling_obj = base_info.get("flipkartSellingPrice")
        selling_dict = selling_obj if isinstance(selling_obj, dict) else {}
        special_obj = base_info.get("flipkartSpecialPrice")
        special_dict = special_obj if isinstance(special_obj, dict) else {}
        mrp_obj = base_info.get("maximumRetailPrice")
        mrp_dict = mrp_obj if isinstance(mrp_obj, dict) else {}

        selling_price = _to_decimal(selling_dict.get("amount"))
        special_price = _to_decimal(special_dict.get("amount"))
        mrp = _to_decimal(mrp_dict.get("amount"))
        discount_pct = _to_float(base_info.get("discountPercentage"))

        currency = (
            _to_optional_str(selling_dict.get("currency"))
            or _to_optional_str(special_dict.get("currency"))
            or _to_optional_str(mrp_dict.get("currency"))
            or self.currency
        )

        price: Optional[NormalizedPrice] = None
        if any(v is not None for v in (selling_price, special_price, mrp)):
            try:
                price = NormalizedPrice(
                    currency=currency,
                    selling_price=selling_price,
                    special_price=special_price,
                    mrp=mrp,
                    discount_percentage=discount_pct,
                )
            except ValidationError:
                return _FlipkartParseResult(
                    error_code="invalid_upstream_response",
                    error_message="Flipkart Affiliate API returned invalid pricing values.",
                )

        raw_specs = category_info.get("keySpecs")
        key_specs = [s.strip() for s in raw_specs if isinstance(s, str) and s.strip()] if isinstance(raw_specs, list) else []

        raw_offers = base_info.get("offers")
        offers = [o.strip() for o in raw_offers if isinstance(o, str) and o.strip()] if isinstance(raw_offers, list) else []

        api_product_url = _to_optional_str(base_info.get("productUrl"))
        affiliate_url = self.build_affiliate_url(api_product_url, normalized_url)

        try:
            normalized = NormalizedProduct(
                marketplace_code=self.code,
                marketplace_name=self.name,
                external_product_id=product_id,
                canonical_url=normalized_url,
                affiliate_url=affiliate_url,
                title=_to_optional_str(base_info.get("title")),
                brand=_to_optional_str(base_info.get("productBrand")),
                description=_to_optional_str(base_info.get("productDescription")),
                category_path=_to_optional_str(base_info.get("categoryPath")),
                image_urls=image_urls,
                key_specs=key_specs,
                offers=offers,
                price=price,
                in_stock=_to_optional_bool(base_info.get("inStock")),
                cod_available=_to_optional_bool(base_info.get("codAvailable")),
            )
        except ValidationError:
            return _FlipkartParseResult(
                error_code="invalid_upstream_response",
                error_message="Flipkart Affiliate API returned product metadata that failed schema validation.",
            )

        return _FlipkartParseResult(product=normalized)

    def _parse_flipkart_payload(
        self,
        payload: Dict[str, Any],
        fallback_pid: str,
        normalized_url: str,
    ) -> Optional[NormalizedProduct]:
        """Backward-compatible helper returning NormalizedProduct or None."""
        return self._parse_flipkart_payload_safe(payload, fallback_pid, normalized_url).product
