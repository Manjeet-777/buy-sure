"""Curated product catalogue, source verification, and video reference ORM models."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

JSONVariant = JSON().with_variant(JSONB, "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CuratedProduct(Base):
    """Curated, version-controlled product entry with verified manufacturer specifications."""

    __tablename__ = "curated_products"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    brand: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    model: Mapped[str] = mapped_column(String(160), nullable=False)
    variant: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    subcategory: Mapped[str] = mapped_column(String(80), nullable=False)

    manufacturer_url: Mapped[str] = mapped_column(Text, nullable=False)
    flipkart_pid: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, unique=True, index=True)
    flipkart_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    amazon_asin: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, unique=True, index=True)
    amazon_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    specifications: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    source_urls: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)
    image_references: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)
    alternative_product_ids: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)

    provenance_label: Mapped[str] = mapped_column(
        String(48), nullable=False, default="CURATED_PROTOTYPE_DATA"
    )
    verification_status: Mapped[str] = mapped_column(
        String(48), nullable=False, default="manufacturer_verified"
    )
    last_verified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    video_references: Mapped[list[CuratedVideoReference]] = relationship(
        back_populates="curated_product",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class CuratedVideoReference(Base):
    """Manually verified YouTube video reference linked to a curated product."""

    __tablename__ = "curated_video_references"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    curated_product_id: Mapped[str] = mapped_column(
        ForeignKey("curated_products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    video_id: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    channel: Mapped[str] = mapped_column(String(160), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    video_category: Mapped[str] = mapped_column(String(48), nullable=False)  # unboxing | detailed_review | long_term | comparison
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    curated_product: Mapped[CuratedProduct] = relationship(back_populates="video_references")
