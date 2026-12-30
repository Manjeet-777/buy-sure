"""Phase 3 API routes: Product Quality Scoring, Smart Comparison, Preference Recommendations, Alternatives."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.base import get_db
from app.models.catalog import CuratedProduct
from app.schemas.intelligence import (
    PreferenceRecommendRequest,
    PreferenceRecommendResponse,
    ProductAlternativesResponse,
    ProductCompareRequest,
    ProductComparisonResponse,
    ProductQualityScoreResponse,
)
from app.services.comparison_engine import (
    CatalogLookupError,
    compare_curated_products,
    get_product_alternatives,
    recommend_by_preference,
)
from app.services.intelligence_scoring import score_curated_product

router = APIRouter(tags=["intelligence"])


@router.get("/api/v1/catalog/{product_id}/score", response_model=ProductQualityScoreResponse)
def get_product_quality_score(
    product_id: str,
    priority: str = Query(default="overall", max_length=48),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ProductQualityScoreResponse:
    """Return explainable 0-100 product quality score separated from evidence confidence."""
    item = db.get(CuratedProduct, product_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "curated_product_not_found", "message": f"Curated product '{product_id}' not found."},
        )
    if item.amazon_asin and not settings.amazon_analysis_approved:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "analysis_permission_required",
                "message": "Amazon analysis/scoring requires written approval (AMAZON_ANALYSIS_APPROVED=true).",
            },
        )
    return score_curated_product(item, priority=priority)


@router.post("/api/v1/products/compare", response_model=ProductComparisonResponse)
def compare_products_endpoint(
    payload: ProductCompareRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ProductComparisonResponse:
    """Compare 2 or 3 curated products within the same category."""
    try:
        return compare_curated_products(
            db,
            payload.product_ids,
            settings,
            custom_weights=payload.custom_weights,
        )
    except CatalogLookupError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.post("/api/v1/products/recommend", response_model=PreferenceRecommendResponse)
def recommend_products_endpoint(
    payload: PreferenceRecommendRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PreferenceRecommendResponse:
    """Recommend curated products in a category based on user priorities and configurable weights."""
    try:
        return recommend_by_preference(db, payload, settings)
    except CatalogLookupError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.get("/api/v1/catalog/{product_id}/alternatives", response_model=ProductAlternativesResponse)
def get_alternatives_endpoint(
    product_id: str,
    priority: str = Query(default="overall", max_length=48),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ProductAlternativesResponse:
    """Return category-compatible alternatives with spec similarity and review trade-offs."""
    try:
        return get_product_alternatives(db, product_id, settings, priority=priority)
    except CatalogLookupError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc
