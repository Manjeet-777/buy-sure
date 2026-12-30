"""Pydantic schemas for YouTube Data API v3 product video discovery."""

from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class YouTubeVideoItem(BaseModel):
    """Normalized metadata for a single embeddable YouTube product video."""

    video_id: str
    title: str
    description: str = ""
    channel_title: str
    channel_id: Optional[str] = None
    thumbnail_url: Optional[str] = None
    published_at: Optional[str] = None
    duration: Optional[str] = None
    duration_iso: Optional[str] = None
    view_count: Optional[int] = None
    like_count: Optional[int] = None
    embeddable: Optional[bool] = None
    video_url: str
    search_category: str
    relevance_match: str = "exact_model"
    variant_note: Optional[str] = None
    retrieved_at: datetime


class ProductVideosResponse(BaseModel):
    """Typed API response for GET /api/v1/products/{product_id}/videos."""

    product_id: str
    product_name: str
    category: str
    source: str = "YouTube"
    status: str
    message: str
    cached: bool = False
    fallback_search_url: str
    categories: List[str] = Field(default_factory=list)
    videos: Dict[str, List[YouTubeVideoItem]] = Field(default_factory=dict)
    total_videos: int = 0
    last_updated: datetime
