"""Strict URL validation, SSRF mitigation, and safe outbound HTTP client helpers."""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass
from typing import Iterable, Optional
from urllib.parse import SplitResult, parse_qsl, urlencode, urlsplit

import httpx

MAX_URL_LENGTH = 2048
_CONTROL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f]")

_TRACKING_PARAM_PREFIXES = ("utm_", "pf_rd_", "pd_rd_", "affextparam", "otracker")
_SENSITIVE_OR_TRACKING_PARAMS = frozenset(
    {
        "fbclid",
        "gclid",
        "msclkid",
        "igshid",
        "mc_cid",
        "mc_eid",
        "ref",
        "ref_",
        "qid",
        "sr",
        "keywords",
        "ssid",
        "ppt",
        "ppn",
        "lid",
        "affid",
        "token",
        "access_token",
        "auth",
        "auth_token",
        "session",
        "session_id",
        "sessionid",
        "sid",
        "jsessionid",
        "secret",
        "api_key",
        "apikey",
        "signature",
        "sig",
        "code",
        "state",
    }
)


def sanitize_query_string(raw_query: str) -> str:
    """Strip tracking, session, auth, and token parameters while preserving product identifiers."""
    if not raw_query:
        return ""
    kept: list[tuple[str, str]] = []
    for key, value in parse_qsl(raw_query, keep_blank_values=False):
        lowered = key.strip().lower()
        if not lowered:
            continue
        if lowered in _SENSITIVE_OR_TRACKING_PARAMS:
            continue
        if any(lowered.startswith(prefix) for prefix in _TRACKING_PARAM_PREFIXES):
            continue
        if any(marker in lowered for marker in ("token", "session", "secret", "password", "auth")):
            continue
        kept.append((key, value))
    return urlencode(kept)


class URLValidationError(ValueError):
    """Raised when a user-submitted URL violates BuySure's security policy."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class ValidatedURL:
    """Sanitized, allowlist-verified URL components."""

    raw_url: str
    normalized_url: str
    scheme: str
    hostname: str
    path: str
    query: str
    parsed: SplitResult


def _is_ip_literal(hostname: str) -> bool:
    """Return True if hostname is an IPv4/IPv6 address literal."""
    candidate = hostname.strip("[]")
    try:
        ipaddress.ip_address(candidate)
        return True
    except ValueError:
        return False


def validate_product_url(raw_url: str, allowed_domains: Optional[Iterable[str]] = None) -> ValidatedURL:
    """
    Strictly validate a user-submitted product URL without performing any network request.

    Enforces:
    - Non-empty string, max length <= 2048, no control/whitespace characters
    - HTTPS scheme only
    - No userinfo (user:pass@)
    - No explicit non-standard port
    - No IP literals, localhost, or .local/.internal domains
    - Exact match against allowed marketplace domains when supplied
    """
    if not isinstance(raw_url, str):
        raise URLValidationError("invalid_type", "Product URL must be a string.")

    trimmed = raw_url.strip()
    if not trimmed:
        raise URLValidationError("empty_url", "Product URL cannot be empty.")

    if len(trimmed) > MAX_URL_LENGTH:
        raise URLValidationError("url_too_long", f"Product URL exceeds maximum length of {MAX_URL_LENGTH} characters.")

    if _CONTROL_CHAR_RE.search(trimmed) or any(ch.isspace() for ch in trimmed):
        raise URLValidationError("invalid_characters", "Product URL contains whitespace or control characters.")

    try:
        parsed = urlsplit(trimmed)
    except ValueError as exc:
        raise URLValidationError("malformed_url", "Product URL could not be parsed.") from exc

    scheme = parsed.scheme.lower()
    if scheme != "https":
        raise URLValidationError("unsupported_scheme", "Only HTTPS product URLs are accepted.")

    if parsed.username is not None or parsed.password is not None:
        raise URLValidationError("userinfo_disallowed", "Embedded credentials in URLs are not allowed.")

    if not parsed.netloc or not parsed.hostname:
        raise URLValidationError("missing_host", "Product URL must contain a valid hostname.")

    # Check explicit port safely (urlsplit raises ValueError on invalid port)
    try:
        port = parsed.port
    except ValueError as exc:
        raise URLValidationError("invalid_port", "Product URL contains an invalid port.") from exc

    if port is not None and port != 443:
        raise URLValidationError("non_standard_port", "Non-standard ports are not permitted.")

    hostname = parsed.hostname.lower().rstrip(".")
    if not hostname:
        raise URLValidationError("invalid_host", "Hostname must be a non-empty public domain.")

    if _is_ip_literal(hostname):
        raise URLValidationError("ip_literal_disallowed", "IP address URLs are not permitted.")

    if hostname == "localhost" or hostname.endswith((".local", ".internal", ".localhost")):
        raise URLValidationError("internal_host_disallowed", "Local or internal hostnames are not permitted.")

    if "." not in hostname:
        raise URLValidationError("invalid_host", "Hostname must be a fully qualified public domain.")

    if allowed_domains is not None:
        normalized_allowlist = {domain.lower().rstrip(".") for domain in allowed_domains}
        if hostname not in normalized_allowlist:
            raise URLValidationError(
                "domain_not_allowed",
                f"Hostname '{hostname}' is not in the supported marketplace allowlist.",
            )

    sanitized_query = sanitize_query_string(parsed.query)
    normalized_url = f"https://{hostname}{parsed.path or '/'}"
    if sanitized_query:
        normalized_url = f"{normalized_url}?{sanitized_query}"

    return ValidatedURL(
        raw_url=raw_url,
        normalized_url=normalized_url,
        scheme=scheme,
        hostname=hostname,
        path=parsed.path or "/",
        query=sanitized_query,
        parsed=parsed,
    )


def validate_image_url(raw_url: str, allowed_hosts: Iterable[str]) -> Optional[str]:
    """Validate an upstream product image URL against an approved HTTPS CDN host allowlist."""
    if not isinstance(raw_url, str):
        return None
    candidate = raw_url.strip()
    if not candidate:
        return None
    if candidate.startswith("http://img.fkcdn.com/") or candidate.startswith("http://rukminim"):
        candidate = "https://" + candidate[len("http://") :]
    try:
        validated = validate_product_url(candidate, allowed_domains=allowed_hosts)
    except URLValidationError:
        return None
    return validated.normalized_url


def validate_api_base_url(base_url: str, trusted_hosts: Iterable[str]) -> ValidatedURL:
    """Validate an upstream API base URL against explicitly trusted API hosts."""
    return validate_product_url(base_url, allowed_domains=trusted_hosts)


def create_safe_api_client(
    base_url: str,
    timeout_seconds: float = 10.0,
    trusted_hosts: Optional[Iterable[str]] = None,
) -> httpx.AsyncClient:
    """
    Create an HTTPX AsyncClient locked to an explicit HTTPS API base URL.

    Redirects are disabled by default to prevent open-redirect SSRF pivots.
    """
    validated = validate_product_url(base_url, allowed_domains=trusted_hosts)
    return httpx.AsyncClient(
        base_url=f"https://{validated.hostname}",
        timeout=httpx.Timeout(timeout_seconds),
        follow_redirects=False,
        headers={"Accept": "application/json", "User-Agent": "BuySure/0.1 (+authorized-api-client)"},
    )
