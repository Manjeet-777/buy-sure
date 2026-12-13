"""Central registry of supported marketplace connectors."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from app.connectors.base import MarketplaceConnector
from app.connectors.marketplaces.amazon_in import AmazonIndiaConnector
from app.connectors.marketplaces.croma import CromaConnector
from app.connectors.marketplaces.flipkart import FlipkartConnector
from app.connectors.marketplaces.meesho import MeeshoConnector
from app.connectors.marketplaces.myntra import MyntraConnector
from app.connectors.marketplaces.reliance_digital import RelianceDigitalConnector
from app.core.config import Settings, get_settings


class MarketplaceRegistry:
    """Maintains independent marketplace connectors and strict domain allowlists."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        resolved_settings = settings or get_settings()
        self._connectors: List[MarketplaceConnector] = [
            FlipkartConnector(settings=resolved_settings),
            AmazonIndiaConnector(settings=resolved_settings),
            MyntraConnector(),
            MeeshoConnector(),
            CromaConnector(),
            RelianceDigitalConnector(),
        ]
        self._by_code: Dict[str, MarketplaceConnector] = {c.code: c for c in self._connectors}

    def list_connectors(self) -> List[MarketplaceConnector]:
        return list(self._connectors)

    def get_by_code(self, code: str) -> Optional[MarketplaceConnector]:
        return self._by_code.get(code)

    def all_allowed_domains(self) -> Tuple[str, ...]:
        domains: List[str] = []
        for connector in self._connectors:
            domains.extend(connector.allowed_domains)
        return tuple(domains)

    def detect_by_hostname(self, hostname: str) -> Optional[MarketplaceConnector]:
        for connector in self._connectors:
            if connector.matches_hostname(hostname):
                return connector
        return None
