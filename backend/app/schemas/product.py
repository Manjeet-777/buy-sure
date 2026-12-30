"""Product URL resolution and normalized product schemas."""

from __future__ import annotations

import json
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.marketplace import ConnectorStatus

MAX_PRICE_AMOUNT = Decimal("99999999999999.99")
PRICE_QUANT = Decimal("0.01")


class DataSourceType(str, Enum):
    """Explicit origin of returned product fields."""

    LIVE_API = "live_api"
    CACHED = "cached"
    USER_PROVIDED = "user_provided"
    UNAVAILABLE = "unavailable"


class ProvenanceMetadata(BaseModel):
    """Auditability metadata attached to every resolved product payload."""

    data_source: DataSourceType
    connector_status: ConnectorStatus
    retrieved_at: datetime
    provider_name: str
    notes: Optional[str] = None


class NormalizedPrice(BaseModel):
    """Normalized pricing snapshot returned by an authorized connector."""

    currency: str = "INR"
    selling_price: Optional[Decimal] = None
    special_price: Optional[Decimal] = None
    mrp: Optional[Decimal] = None
    discount_percentage: Optional[float] = None

    @field_validator("selling_price", "special_price", "mrp")
    @classmethod
    def validate_positive_finite_price(cls, value: Optional[Decimal]) -> Optional[Decimal]:
        if value is None:
            return None
        if not value.is_finite():
            raise ValueError("Price must be a finite decimal number.")
        if value <= 0:
            raise ValueError("Price must be strictly positive.")
        if value > MAX_PRICE_AMOUNT:
            raise ValueError(f"Price exceeds maximum supported bound of {MAX_PRICE_AMOUNT}.")
        return value.quantize(PRICE_QUANT, rounding=ROUND_HALF_UP)

    @field_validator("discount_percentage")
    @classmethod
    def validate_discount_percentage(cls, value: Optional[float]) -> Optional[float]:
        if value is None:
            return None
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError("Discount percentage must be finite.")
        if value < 0 or value > 100:
            raise ValueError("Discount percentage must be between 0 and 100.")
        return value


class NormalizedProduct(BaseModel):
    """Unified product representation independent of marketplace schema."""

    marketplace_code: str
    marketplace_name: str
    external_product_id: Optional[str] = None
    canonical_url: str
    affiliate_url: Optional[str] = None
    title: Optional[str] = None
    brand: Optional[str] = None
    description: Optional[str] = None
    category_path: Optional[str] = None
    image_urls: List[str] = Field(default_factory=list)
    key_specs: List[str] = Field(default_factory=list)
    offers: List[str] = Field(default_factory=list)
    price: Optional[NormalizedPrice] = None
    in_stock: Optional[bool] = None
    cod_available: Optional[bool] = None


class PriceHistoryPoint(BaseModel):
    """Single observed price snapshot stored by BuySure."""

    observed_at: datetime
    price: Decimal
    currency: str = "INR"
    source: str = "live_api"


class PriceSummary(BaseModel):
    """Aggregated statistics computed strictly from BuySure-observed snapshots."""

    observation_count: int = 0
    latest_price: Optional[Decimal] = None
    min_price: Optional[Decimal] = None
    max_price: Optional[Decimal] = None
    average_price: Optional[Decimal] = None
    currency: str = "INR"
    sufficient_history: bool = False
    note: str = ""


class ReviewInsightsPayload(BaseModel):
    """Review analysis derived exclusively from user-provided or authorized review text."""

    source_label: str = "User provided"
    retrieved_at: Optional[datetime] = None
    review_count: int = 0
    positive_count: int = 0
    neutral_count: int = 0
    negative_count: int = 0
    sentiment_score: Optional[float] = None
    summary: Optional[str] = None
    pros: List[str] = Field(default_factory=list)
    cons: List[str] = Field(default_factory=list)
    recurring_concerns: List[str] = Field(default_factory=list)
    aspects: dict[str, str] = Field(default_factory=dict)
    limitations: Optional[str] = None


class VideoInsightItem(BaseModel):
    """Optional YouTube video metadata and permitted/user-provided transcript key points."""

    video_id: str
    title: str
    channel_title: Optional[str] = None
    published_at: Optional[str] = None
    thumbnail_url: Optional[str] = None
    transcript_source: Optional[str] = None
    key_points: List[str] = Field(default_factory=list)


class EvidenceCoverageItem(BaseModel):
    source: str
    available: bool
    detail: Optional[str] = None


class BackendRecommendation(BaseModel):
    """Explainable buying recommendation backed solely by available, permitted evidence."""

    decision: str
    explanation: str
    reasons: List[str] = Field(default_factory=list)
    confidence: Optional[float] = None
    confidence_calibrated: bool = False
    evidence_coverage: List[EvidenceCoverageItem] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)


class ProductResolveRequest(BaseModel):
    """Request payload for POST /api/v1/products/resolve."""

    url: str = Field(..., min_length=1, max_length=2048, description="HTTPS product URL from a supported marketplace")

    @field_validator("url")
    @classmethod
    def reject_blank_url(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Product URL cannot be blank.")
        return trimmed


def _normalize_string_list(value: Any) -> List[str]:
    """Normalize list-like editorial fields (list, single string, JSON-encoded array, or None) to List[str]."""
    if value is None or isinstance(value, bool):
        return []
    if isinstance(value, (list, tuple)):
        return [str(item).strip() for item in value if item is not None and str(item).strip()]
    if isinstance(value, str):
        trimmed = value.strip()
        if not trimmed:
            return []
        if trimmed.startswith("[") and trimmed.endswith("]"):
            try:
                parsed = json.loads(trimmed)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if item is not None and str(item).strip()]
            except ValueError:
                pass
        return [trimmed]
    return []


class SeedEditorialDetails(BaseModel):
    """Normalized editorial positioning and list-based guidance derived from specifications."""

    model_config = ConfigDict(extra="allow")

    assessment_source_label: str = "AI-generated product assessment"
    overview: Optional[str] = None
    positioning: Optional[str] = None
    best_for: List[str] = Field(default_factory=list)
    not_ideal_for: List[str] = Field(default_factory=list)
    best_use_cases: List[str] = Field(default_factory=list)
    who_should_buy: List[str] = Field(default_factory=list)
    who_should_avoid: List[str] = Field(default_factory=list)
    key_strengths: List[str] = Field(default_factory=list)
    main_disadvantages: List[str] = Field(default_factory=list)
    strengths_from_specifications: List[str] = Field(default_factory=list)
    tradeoffs_from_specifications: List[str] = Field(default_factory=list)
    performance_assessment: Optional[str] = None
    build_quality_assessment: Optional[str] = None
    feature_usability_assessment: Optional[str] = None
    value_for_money: Optional[str] = None
    buying_considerations: List[str] = Field(default_factory=list)
    questions_to_consider: List[str] = Field(default_factory=list)
    final_recommendation: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    content_origin: Optional[str] = None

    @field_validator(
        "best_for",
        "not_ideal_for",
        "best_use_cases",
        "who_should_buy",
        "who_should_avoid",
        "key_strengths",
        "main_disadvantages",
        "strengths_from_specifications",
        "tradeoffs_from_specifications",
        "buying_considerations",
        "questions_to_consider",
        "tags",
        mode="before",
    )
    @classmethod
    def coerce_list_fields(cls, value: Any) -> List[str]:
        return _normalize_string_list(value)


class SeedProductDetails(BaseModel):
    """Canonical product metadata loaded from the BuySure database seed/catalog."""

    id: str
    category: str
    brand: str
    model: str
    name: str
    variant: Optional[Any] = None
    description: Optional[str] = None
    description_type: Optional[str] = None
    specifications: Dict[str, Any] = Field(default_factory=dict)
    editorial: SeedEditorialDetails = Field(default_factory=SeedEditorialDetails)
    price_segment_snapshot: Optional[Any] = None
    availability_of_data: Dict[str, Any] = Field(default_factory=dict)
    source_urls: List[str] = Field(default_factory=list)
    source_records: List[Dict[str, Any]] = Field(default_factory=list)
    image_info: Dict[str, Any] = Field(default_factory=dict)


class SeedMarketplaceListingDetails(BaseModel):
    """Marketplace-specific snapshot record linked via product_id."""

    id: str
    product_id: str
    marketplace: str
    country: str = "IN"
    currency: str = "INR"
    product_url: Optional[str] = None
    search_url: Optional[str] = None
    current_price: Optional[Decimal] = None
    mrp: Optional[Decimal] = None
    discount_percent: Optional[float] = None
    rating: Optional[Decimal] = None
    rating_count: Optional[int] = None
    written_review_count: Optional[int] = None
    availability_status: Optional[str] = None
    seller_name: Optional[str] = None
    checked_at: Optional[datetime] = None
    data_status: Optional[str] = None
    listing_kind: Optional[str] = None
    listing_url_status: Optional[str] = None
    price_status: Optional[str] = None
    rating_status: Optional[str] = None


class SeedReviewRecord(BaseModel):
    """Sourced paraphrase or synthetic DEMO review record."""

    id: str
    marketplace: Optional[str] = None
    review_rating: Optional[Decimal] = None
    review_title: Optional[str] = None
    review_text: str
    review_date_label: Optional[str] = None
    verified_purchase: Optional[bool] = None
    sentiment: Optional[str] = None
    is_synthetic: bool = False
    review_record_type: Optional[str] = None
    display_label: Optional[str] = None
    quoted_verbatim: bool = False
    source_url: Optional[str] = None
    topic_tags: List[str] = Field(default_factory=list)


class SeedPricePointRecord(BaseModel):
    """Synthetic illustrative price-history point (never factual historical data)."""

    observed_at: datetime
    price: Decimal
    currency: str = "INR"
    is_synthetic: bool = True
    history_type: Optional[str] = None
    display_label: Optional[str] = None
    warning: Optional[str] = None


class ProductResolveResponse(BaseModel):
    """Structured resolution output showing either live data or an honest unavailable state."""

    resolved: bool
    status_code: str
    message: str
    marketplace_code: str
    marketplace_name: str
    external_product_id: Optional[str] = None
    normalized_url: str
    is_stale: bool = False
    analysis_gated_reason: Optional[str] = None
    resolution_source: Optional[str] = None
    data_mode: Optional[str] = None
    is_live: bool = False
    listing_status: Optional[str] = None
    product_id: Optional[str] = None
    listing_id: Optional[str] = None
    matched_url: Optional[str] = None
    product: Optional[NormalizedProduct] = None
    provenance: ProvenanceMetadata
    recommendation: Optional[BackendRecommendation] = None
    price_history: Optional[List[PriceHistoryPoint]] = None
    price_summary: Optional[PriceSummary] = None
    review_insights: Optional[ReviewInsightsPayload] = None
    video_insights: Optional[List[VideoInsightItem]] = None
    seed_product: Optional[SeedProductDetails] = None
    seed_listing: Optional[SeedMarketplaceListingDetails] = None
    sibling_listings: Optional[List[SeedMarketplaceListingDetails]] = None
    sourced_reviews: Optional[List[SeedReviewRecord]] = None
    demo_reviews: Optional[List[SeedReviewRecord]] = None
    demo_price_history: Optional[List[SeedPricePointRecord]] = None


class ReviewAnalysisRequest(BaseModel):
    """Request payload for POST /api/v1/products/analyze-reviews."""

    reviews: List[str] = Field(default_factory=list, max_length=200)
    raw_text: Optional[str] = Field(default=None, max_length=50_000)
    marketplace_code: Optional[str] = None
    external_product_id: Optional[str] = None
    source_label: str = Field(default="User provided", max_length=80)
    latest_price: Optional[Decimal] = None
    min_observed_price: Optional[Decimal] = None
    max_observed_price: Optional[Decimal] = None
    in_stock: Optional[bool] = None
    amazon_analysis_approved: bool = False


class ReviewAnalysisResponse(BaseModel):
    """Response payload for user-provided review sentiment and recommendation refresh."""

    review_insights: ReviewInsightsPayload
    recommendation: BackendRecommendation
