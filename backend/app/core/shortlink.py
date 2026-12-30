"""SSRF-safe short-link resolver restricted to explicit marketplace short-link domains."""

from __future__ import annotations

from typing import Iterable, Optional
from urllib.parse import urljoin

import httpx

from app.core.security import URLValidationError, ValidatedURL, validate_product_url

SHORTLINK_MARKETPLACE_DOMAINS: dict[str, tuple[str, ...]] = {
    "flipkart": ("fkrt.it", "dl.flipkart.com"),
    "amazon_in": ("amzn.in", "amzn.to"),
}

ALL_SHORTLINK_DOMAINS: tuple[str, ...] = tuple(
    domain for domains in SHORTLINK_MARKETPLACE_DOMAINS.values() for domain in domains
)


def is_shortlink_host(hostname: str) -> bool:
    """Return True if hostname is an explicitly allowlisted marketplace short-link host."""
    normalized = hostname.lower().rstrip(".")
    return normalized in ALL_SHORTLINK_DOMAINS


async def resolve_short_link(
    validated_url: ValidatedURL,
    allowed_final_domains: Iterable[str],
    *,
    allowed_shortlink_domains: Optional[Iterable[str]] = None,
    client: Optional[httpx.AsyncClient] = None,
    timeout_seconds: float = 5.0,
    max_redirects: int = 5,
) -> ValidatedURL:
    """
    Safely resolve an allowlisted marketplace short link without forwarding credentials.

    - Only accepts hosts in `allowed_shortlink_domains` (defaults to `ALL_SHORTLINK_DOMAINS`).
    - Disables automatic redirects (`follow_redirects=False`).
    - Validates EVERY redirect `Location` target against the combined domain allowlist.
    - Never forwards Authorization or marketplace API credentials.
    """
    short_domains = tuple(d.lower().rstrip(".") for d in (allowed_shortlink_domains or ALL_SHORTLINK_DOMAINS))
    final_domains = tuple(d.lower().rstrip(".") for d in allowed_final_domains)
    hop_allowlist = set(short_domains) | set(final_domains)

    if validated_url.hostname not in short_domains:
        raise URLValidationError(
            "shortlink_not_allowed",
            f"Hostname '{validated_url.hostname}' is not an approved short-link domain.",
        )

    current = validated_url
    owns_client = client is None
    http_client = client or httpx.AsyncClient(
        timeout=httpx.Timeout(timeout_seconds),
        follow_redirects=False,
        headers={"User-Agent": "BuySure/0.1 (+shortlink-resolver)"},
    )

    try:
        for _ in range(max_redirects):
            try:
                response = await http_client.head(
                    current.normalized_url,
                    follow_redirects=False,
                    headers={"User-Agent": "BuySure/0.1 (+shortlink-resolver)"},
                )
                if response.status_code == 405:
                    response = await http_client.get(
                        current.normalized_url,
                        follow_redirects=False,
                        headers={"User-Agent": "BuySure/0.1 (+shortlink-resolver)"},
                    )
            except httpx.TimeoutException as exc:
                raise URLValidationError("shortlink_timeout", "Short-link resolution timed out.") from exc
            except httpx.HTTPError as exc:
                raise URLValidationError(
                    "shortlink_unreachable",
                    "Could not safely resolve the marketplace short link.",
                ) from exc

            if response.status_code in (301, 302, 303, 307, 308):
                location = response.headers.get("location")
                if not location:
                    raise URLValidationError(
                        "shortlink_invalid_redirect",
                        "Short link returned a redirect without a Location header.",
                    )
                next_url = urljoin(current.normalized_url, location.strip())
                current = validate_product_url(next_url, allowed_domains=hop_allowlist)
                if current.hostname in final_domains and current.hostname not in short_domains:
                    return current
                continue

            if current.hostname in final_domains:
                return current

            raise URLValidationError(
                "shortlink_unresolved",
                "Short link did not redirect to a supported product page.",
            )

        raise URLValidationError(
            "shortlink_too_many_redirects",
            f"Short link exceeded maximum redirect limit ({max_redirects}).",
        )
    finally:
        if owns_client:
            await http_client.aclose()
