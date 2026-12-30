"""Pydantic schemas for Phase 3 Explainable Product Intelligence, Comparison, and Recommendations."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class AspectScoreItem(BaseModel):
    """Score and explanation for a single category-specific product aspect."""

    aspect_name: str
    score: Optional[float] = None  # 0-100 scale, None when no mentions exist
    weight: float
    positive_mentions: int = 0
    negative_mentions: int = 0
    neutral_mentions: int = 0
    status: str  # scored | no_evidence
    explanation: str


class ScoreBreakdown(BaseModel):
    """Transparent arithmetic breakdown of the 0-100 product quality score."""

    weighted_aspect_score: Optional[float] = None
    severity_penalty: float = 0.0
    covered_aspects: int = 0
    total_category_aspects: int = 0
    formula_summary: str


class ProductQualityScoreResponse(BaseModel):
    """Explainable product quality score separated strictly from evidence confidence."""

    product_id: str
    brand: str
    model: str
    variant: str
    category: str
    subcategory: str
    overall_quality_score: Optional[float] = None  # 0-100, None if insufficient evidence
    scale: str = "0-100"
    evidence_confidence: float
    confidence_calibrated: bool = False
    confidence_explanation: str
    data_source_label: str
    is_simulated: bool
    total_analyzed_reviews: int
    score_breakdown: ScoreBreakdown
    aspect_scores: List[AspectScoreItem]
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    recurring_complaints: List[str] = Field(default_factory=list)
    complaint_severity: Dict[str, str] = Field(default_factory=dict)
    limitations: List[str] = Field(default_factory=list)


class ProductCompareRequest(BaseModel):
    """Request to compare 2 or 3 curated products within the same category."""

    product_ids: List[str] = Field(..., min_length=2, max_length=3)
    custom_weights: Optional[Dict[str, float]] = None

    @field_validator("product_ids")
    @classmethod
    def validate_unique_ids(cls, value: List[str]) -> List[str]:
        cleaned = [v.strip() for v in value if v.strip()]
        if len(set(cleaned)) < 2:
            raise ValueError("Provide at least 2 distinct product IDs to compare.")
        return cleaned


class ComparisonProductSummary(BaseModel):
    product_id: str
    brand: str
    model: str
    variant: str
    subcategory: str
    overall_quality_score: Optional[float] = None
    evidence_confidence: float
    data_source_label: str
    is_simulated: bool
    specifications: Dict[str, Any] = Field(default_factory=dict)
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    recurring_complaints: List[str] = Field(default_factory=list)
    complaint_severity: Dict[str, str] = Field(default_factory=dict)
    best_use_case: str


class AspectComparisonRow(BaseModel):
    aspect_name: str
    scores_by_product: Dict[str, Optional[float]]
    best_product_id: Optional[str] = None


class ProductComparisonResponse(BaseModel):
    category: str
    data_source_label: str
    is_simulated: bool
    products: List[ComparisonProductSummary]
    aspect_comparison: List[AspectComparisonRow]
    key_trade_offs: List[str]
    best_overall_product_id: Optional[str] = None
    best_overall_reason: str
    limitations: List[str]


class PreferenceRecommendRequest(BaseModel):
    """Preference-based recommendation request within a category."""

    category: str = Field(..., min_length=2, max_length=64)
    priority: str = Field(default="overall", max_length=48)
    custom_weights: Optional[Dict[str, float]] = None
    min_confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class RecommendedProductItem(BaseModel):
    product_id: str
    brand: str
    model: str
    variant: str
    preference_score: Optional[float] = None
    overall_quality_score: Optional[float] = None
    evidence_confidence: float
    data_source_label: str
    is_simulated: bool
    reasons: List[str] = Field(default_factory=list)
    trade_offs: List[str] = Field(default_factory=list)


class PreferenceRecommendResponse(BaseModel):
    category: str
    priority: str
    decision: str  # RECOMMENDED | INSUFFICIENT_EVIDENCE
    recommended_product_id: Optional[str] = None
    explanation: str
    weights_used: Dict[str, float]
    ranked_products: List[RecommendedProductItem]
    limitations: List[str]


class AlternativeProductItem(BaseModel):
    product_id: str
    brand: str
    model: str
    variant: str
    subcategory: str
    overall_quality_score: Optional[float] = None
    evidence_confidence: float
    spec_similarity_score: float
    shared_specs: List[str] = Field(default_factory=list)
    trade_offs: List[str] = Field(default_factory=list)
    recommended_for: str


class ProductAlternativesResponse(BaseModel):
    product_id: str
    category: str
    priority: str
    data_source_label: str
    is_simulated: bool
    alternatives: List[AlternativeProductItem]
    limitations: List[str]
