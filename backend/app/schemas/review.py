"""Schemas for validated review ingestion, provenance, ABSA findings, and traceability."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field, field_validator

from app.schemas.product import BackendRecommendation, ReviewInsightsPayload


class ReviewSourceType(str, Enum):
    """Permitted customer review sources (never scraped pages or product-catalog APIs)."""

    USER_PROVIDED = "user_provided"
    AUTHORIZED_API = "authorized_api"
    LICENSED_DATASET = "licensed_dataset"
    SIMULATED_TEST_REVIEWS = "simulated_test_reviews"


class ReviewInputItem(BaseModel):
    """Single structured review item preserving optional metadata without fabrication."""

    text: str = Field(..., min_length=3, max_length=10_000)
    rating: Optional[Decimal] = Field(default=None, ge=Decimal("1"), le=Decimal("5"))
    review_date: Optional[datetime] = None
    verified_purchase: Optional[bool] = None
    reviewer_label: Optional[str] = Field(default=None, max_length=120)

    @field_validator("text")
    @classmethod
    def validate_non_blank_text(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Review text must contain at least 3 non-whitespace characters.")
        return cleaned


class ReviewIngestRequest(BaseModel):
    """Validated ingestion contract for user-provided text, structured JSON, or CSV reviews."""

    reviews: List[ReviewInputItem] = Field(default_factory=list, max_length=250)
    raw_text: Optional[str] = Field(default=None, max_length=100_000)
    csv_content: Optional[str] = Field(default=None, max_length=200_000)
    marketplace_code: Optional[str] = Field(default=None, max_length=48)
    external_product_id: Optional[str] = Field(default=None, max_length=128)
    source_type: ReviewSourceType = ReviewSourceType.USER_PROVIDED
    source_label: str = Field(default="User provided", min_length=1, max_length=120)
    provenance_notes: Optional[str] = Field(default=None, max_length=500)


class IngestedReviewRecord(BaseModel):
    """Normalized representation of a persisted or session-ingested review."""

    id: str
    original_text: str
    review_hash: str
    language: str
    rating: Optional[Decimal] = None
    review_date: Optional[datetime] = None
    verified_purchase: Optional[bool] = None
    reviewer_label: Optional[str] = None
    source_type: str
    source_label: str
    ingested_at: datetime


class ReviewEvidenceQuote(BaseModel):
    """Traceable link between a finding and its supporting review."""

    review_id: str
    quote: str


class AspectFindingResult(BaseModel):
    """Traceable Aspect-Based Sentiment Analysis (ABSA) finding."""

    aspect_name: str
    sentiment: str  # positive | negative | neutral | mixed
    mention_count: int
    positive_mentions: int
    negative_mentions: int
    neutral_mentions: int
    confidence: Optional[float] = None
    supporting_review_ids: List[str] = Field(default_factory=list)
    evidence_quotes: List[ReviewEvidenceQuote] = Field(default_factory=list)


class ReviewThemeResult(BaseModel):
    """Traceable pro, con, recurring complaint, or positive theme."""

    theme_type: str  # pro | con | recurring_complaint | positive_theme
    label: str
    mention_count: int
    severity: Optional[str] = None  # low | medium | high | critical (for complaints)
    frequency_ratio: Optional[float] = None
    supporting_review_ids: List[str] = Field(default_factory=list)
    evidence_quotes: List[ReviewEvidenceQuote] = Field(default_factory=list)


class RatingDistribution(BaseModel):
    """Rating summary computed strictly from reviews that actually supplied a rating."""

    rated_count: int = 0
    average_rating: Optional[Decimal] = None
    counts_by_star: Dict[str, int] = Field(default_factory=dict)
    rating_consistency: Optional[str] = None


class ReviewIngestAndAnalyzeResponse(BaseModel):
    """Full response for review ingestion + traceable ABSA."""

    analysis_run_id: Optional[str] = None
    analysis_version: str
    model_name: str
    data_source_label: str = "USER_PROVIDED_REVIEWS"
    is_simulated: bool = False
    ingested_count: int
    duplicate_count: int
    skipped_count: int
    evidence_confidence: Optional[float] = None
    confidence_calibrated: bool = False
    confidence_explanation: Optional[str] = None
    complaint_severity: Dict[str, str] = Field(default_factory=dict)
    ingested_reviews: List[IngestedReviewRecord]
    review_insights: ReviewInsightsPayload
    rating_distribution: RatingDistribution
    aspect_findings: List[AspectFindingResult]
    themes: List[ReviewThemeResult]
    recommendation: BackendRecommendation


class ProductIntelligenceResponse(BaseModel):
    """Product-specific intelligence response for a curated catalogue product."""

    product_id: str
    brand: str
    model: str
    variant: str
    category: str
    data_source_label: str
    is_simulated: bool
    provenance_notes: str
    total_analyzed_reviews: int
    evidence_confidence: Optional[float] = None
    confidence_calibrated: bool = False
    confidence_explanation: str
    complaint_severity: Dict[str, str] = Field(default_factory=dict)
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    recurring_issues: List[str] = Field(default_factory=list)
    aspect_findings: List[AspectFindingResult] = Field(default_factory=list)
    themes: List[ReviewThemeResult] = Field(default_factory=list)
    review_insights: ReviewInsightsPayload
    recommendation: BackendRecommendation
