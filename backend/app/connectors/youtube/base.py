"""YouTube product intelligence abstraction (Milestone 2+)."""

from __future__ import annotations

from abc import ABC, abstractmethod


class YouTubeIntelligenceProvider(ABC):
    """Abstract provider for YouTube Data API v3 discovery and authorized transcript analysis."""

    provider_code: str = "youtube_data_api_v3"

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True when authorized YOUTUBE_API_KEY is present."""
