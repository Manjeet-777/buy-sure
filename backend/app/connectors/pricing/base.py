"""Pricing intelligence provider abstraction (disabled until authorized in Milestone 2+)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional


class PricingIntelligenceProvider(ABC):
    """Abstract provider for historical price intelligence (e.g., BuyHatke once authorized)."""

    provider_code: str
    enabled: bool = False

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True only when documentation, credentials, and written permission exist."""


class BuyHatkePricingStub(PricingIntelligenceProvider):
    """Disabled placeholder for BuyHatke Pricing Intelligence."""

    provider_code = "buyhatke"
    enabled = False

    def is_configured(self) -> bool:
        return False

    def status_reason(self) -> Optional[str]:
        return "Disabled until official BuyHatke API documentation, credentials, and written data-use permission are obtained."
