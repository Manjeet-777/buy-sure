"""Strict URL validation, SSRF mitigation, and safe outbound HTTP client helpers."""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass
from typing import Iterable, Optional
from urllib.parse import SplitResult, urlsplit

import httpx

MAX_URL_LENGTH = 2048
_CONTROL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f]")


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

    normalized_url = f"https://{hostname}{parsed.path or '/'}"
    if parsed.query:
        normalized_url = f"{normalized_url}?{parsed.query}"

    return ValidatedURL(
        raw_url=raw_url,
        normalized_url=normalized_url,
        scheme=scheme,
        hostname=hostname,
        path=parsed.path or "/",
        query=parsed.query,
        parsed=parsed,
    )


def create_safe_api_client(base_url: str, timeout_seconds: float = 10.0) -> httpx.AsyncClient:
    """
    Create an HTTPX AsyncClient locked to an explicit HTTPS API base URL.

    Redirects are disabled by default to prevent open-redirect SSRF pivots.
    """
    validated = validate_product_url(base_url)
    return httpx.AsyncClient(
        base_url=f"https://{validated.hostname}",
        timeout=httpx.Timeout(timeout_seconds),
        follow_redirects=False,
        headers={"Accept": "application/json", "User-Agent": "BuySure/0.1 (+authorized-api-client)"},
    )
