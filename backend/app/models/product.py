"""Normalized product, marketplace listing, price snapshot, and resolution provenance models."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.marketplace import MarketplaceRecord

JSONVariant = JSON().with_variant(JSONB, "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Product(Base):
    """Canonical product entity shared across marketplaces in future entity matching."""

    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    canonical_title: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    brand: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    model: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    variant: Mapped[Optional[dict]] = mapped_column(JSONVariant, nullable=True)
    category_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    specifications: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    editorial: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    image_info: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    source_urls: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)
    source_records: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)
    metadata_json: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    is_seed_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    # DB FK uses ondelete="SET NULL", so ORM must NOT cascade-delete listings/price history.
    listings: Mapped[list[ProductListing]] = relationship(back_populates="product", passive_deletes=True)


class ProductListing(Base):
    """Marketplace-specific product listing identified by (marketplace_code, external_product_id)."""

    __tablename__ = "product_listings"
    __table_args__ = (
        UniqueConstraint("marketplace_code", "external_product_id", name="uq_marketplace_external_product"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_id: Mapped[Optional[str]] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    # UniqueConstraint(marketplace_code, external_product_id) already indexes marketplace_code as leading column.
    marketplace_code: Mapped[str] = mapped_column(
        ForeignKey("marketplaces.code", ondelete="RESTRICT"),
        nullable=False,
    )
    external_product_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    canonical_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    title: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    brand: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="INR")
    current_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(16, 2), nullable=True)
    mrp: Mapped[Optional[Decimal]] = mapped_column(Numeric(16, 2), nullable=True)
    discount_percent: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    rating: Mapped[Optional[Decimal]] = mapped_column(Numeric(3, 2), nullable=True)
    rating_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    written_review_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    in_stock: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    availability_status: Mapped[Optional[str]] = mapped_column(String(48), nullable=True)
    seller_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    listing_kind: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    data_status: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    search_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_seed_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    checked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    data_source: Mapped[str] = mapped_column(String(32), nullable=False, default="unavailable")
    connector_status: Mapped[str] = mapped_column(String(32), nullable=False)
    raw_metadata: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    product: Mapped[Optional[Product]] = relationship(back_populates="listings")
    marketplace: Mapped[MarketplaceRecord] = relationship()
    price_snapshots: Mapped[list[PriceSnapshot]] = relationship(
        back_populates="listing",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class PriceSnapshot(Base):
    """Point-in-time price observation with strict source provenance."""

    __tablename__ = "price_snapshots"
    __table_args__ = (
        Index("ix_price_snapshots_listing_observed", "listing_id", "observed_at"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    listing_id: Mapped[str] = mapped_column(ForeignKey("product_listings.id", ondelete="CASCADE"), nullable=False)
    product_id: Mapped[Optional[str]] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=True, index=True)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="INR")
    selling_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(16, 2), nullable=True)
    special_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(16, 2), nullable=True)
    mrp: Mapped[Optional[Decimal]] = mapped_column(Numeric(16, 2), nullable=True)
    in_stock: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    data_source: Mapped[str] = mapped_column(String(32), nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    history_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    display_label: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    warning: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    listing: Mapped[ProductListing] = relationship(back_populates="price_snapshots")


class ResolutionLog(Base):
    """Audit log of product URL resolution attempts (stores sanitized URL & status, never secrets)."""

    __tablename__ = "resolution_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    submitted_url: Mapped[str] = mapped_column(Text, nullable=False)
    marketplace_code: Mapped[Optional[str]] = mapped_column(
        ForeignKey("marketplaces.code", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    external_product_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    connector_status: Mapped[str] = mapped_column(String(32), nullable=False)
    data_source: Mapped[str] = mapped_column(String(32), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)


class YouTubeVideoCache(Base):
    """Short-lived YouTube Data API v3 discovery cache per canonical product (max 30-day retention)."""

    __tablename__ = "youtube_video_caches"
    __table_args__ = (
        UniqueConstraint("product_id", "search_version", name="uq_youtube_cache_product_version"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    search_version: Mapped[str] = mapped_column(String(32), nullable=False, default="yt-v1")
    payload_json: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
