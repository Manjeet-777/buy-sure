"""Customer review, provenance, analysis run, aspect finding, and theme ORM models."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

JSONVariant = JSON().with_variant(JSONB, "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CustomerReview(Base):
    """Ingested customer review with preserved original text and explicit source provenance."""

    __tablename__ = "customer_reviews"
    __table_args__ = (
        Index("ix_customer_reviews_listing_hash", "listing_id", "review_hash"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    listing_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("product_listings.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    marketplace_code: Mapped[Optional[str]] = mapped_column(
        ForeignKey("marketplaces.code", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    external_product_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    review_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    review_title: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown")

    # Never fabricated: remains NULL unless explicitly supplied by the authorized source or user.
    rating: Mapped[Optional[Decimal]] = mapped_column(Numeric(3, 2), nullable=True)
    review_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    review_date_label: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    verified_purchase: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    reviewer_label: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sentiment: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    review_record_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    display_label: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    quoted_verbatim: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    topic_tags: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)

    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="user_provided")
    source_label: Mapped[str] = mapped_column(String(120), nullable=False, default="User provided")
    provenance_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)


class ReviewAnalysisRun(Base):
    """Versioned execution of the Review Intelligence Engine over a set of ingested reviews."""

    __tablename__ = "review_analysis_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    listing_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("product_listings.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    marketplace_code: Mapped[Optional[str]] = mapped_column(
        ForeignKey("marketplaces.code", ondelete="SET NULL"),
        nullable=True,
    )
    external_product_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)

    analysis_version: Mapped[str] = mapped_column(String(32), nullable=False, default="absa-v1.0")
    model_name: Mapped[str] = mapped_column(String(80), nullable=False, default="lexicon-multilingual-v1")
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="user_provided")

    review_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    positive_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    neutral_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    negative_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    mixed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    average_rating: Mapped[Optional[Decimal]] = mapped_column(Numeric(3, 2), nullable=True)
    rating_consistency: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    overall_sentiment_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    evidence_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    confidence_calibrated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    limitations: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    aspect_findings: Mapped[list[ReviewAspectFinding]] = relationship(
        back_populates="analysis_run",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    themes: Mapped[list[ReviewTheme]] = relationship(
        back_populates="analysis_run",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class ReviewAspectFinding(Base):
    """Aspect-based sentiment finding traced to supporting review IDs and quotes."""

    __tablename__ = "review_aspect_findings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    analysis_run_id: Mapped[str] = mapped_column(
        ForeignKey("review_analysis_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    aspect_name: Mapped[str] = mapped_column(String(80), nullable=False)
    sentiment: Mapped[str] = mapped_column(String(24), nullable=False)
    mention_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    positive_mentions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    negative_mentions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    neutral_mentions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    supporting_review_ids: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)
    evidence_quotes: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)

    analysis_run: Mapped[ReviewAnalysisRun] = relationship(back_populates="aspect_findings")


class ReviewTheme(Base):
    """Evidence-backed pro, con, recurring complaint, or positive theme traced to reviews."""

    __tablename__ = "review_themes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    analysis_run_id: Mapped[str] = mapped_column(
        ForeignKey("review_analysis_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    theme_type: Mapped[str] = mapped_column(String(32), nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    mention_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    supporting_review_ids: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)
    evidence_quotes: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)

    analysis_run: Mapped[ReviewAnalysisRun] = relationship(back_populates="themes")
