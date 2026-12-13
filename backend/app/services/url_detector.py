"""Marketplace URL detection and strict allowlist validation service."""

from __future__ import annotations

from dataclasses import dataclass

from app.connectors.base import MarketplaceConnector
from app.connectors.registry import MarketplaceRegistry
from app.core.security import URLValidationError, ValidatedURL, validate_product_url


@dataclass(frozen=True)
class DetectedMarketplaceURL:
    """Result of validating a URL and matching it to a registered marketplace connector."""

    validated_url: ValidatedURL
    connector: MarketplaceConnector


def detect_marketplace_url(raw_url: str, registry: MarketplaceRegistry) -> DetectedMarketplaceURL:
    """Validate URL against strict security policy and match to an exact allowlisted marketplace."""
    validated = validate_product_url(raw_url, allowed_domains=registry.all_allowed_domains())
    connector = registry.detect_by_hostname(validated.hostname)
    if connector is None:
        raise URLValidationError(
            "unsupported_marketplace",
            f"No marketplace connector registered for hostname '{validated.hostname}'.",
        )
    return DetectedMarketplaceURL(validated_url=validated, connector=connector)
