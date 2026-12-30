"""Schemas for the curated product catalogue and source verification metadata."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class CuratedVideoReferenceSchema(BaseModel):
    video_id: str
    title: str
    channel: str
    url: str
    video_category: str
    verified_at: datetime


class CuratedProductSchema(BaseModel):
    id: str
    brand: str
    model: str
    variant: str
    category: str
    subcategory: str
    manufacturer_url: str
    flipkart_pid: Optional[str] = None
    flipkart_url: Optional[str] = None
    amazon_asin: Optional[str] = None
    amazon_url: Optional[str] = None
    specifications: Dict[str, Any] = Field(default_factory=dict)
    source_urls: List[str] = Field(default_factory=list)
    image_references: List[str] = Field(default_factory=list)
    alternative_product_ids: List[str] = Field(default_factory=list)
    video_references: List[CuratedVideoReferenceSchema] = Field(default_factory=list)
    provenance_label: str
    verification_status: str
    last_verified_at: datetime


class CuratedCatalogListResponse(BaseModel):
    products: List[CuratedProductSchema]
    total: int
