"""Curated product catalogue inspection endpoints."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import Settings, get_settings
from app.models.base import get_db
from app.models.catalog import CuratedProduct
from app.schemas.catalog import (
    CuratedCatalogListResponse,
    CuratedProductSchema,
    CuratedVideoReferenceSchema,
)
from app.schemas.review import (
    IngestedReviewRecord,
    ProductIntelligenceResponse,
    ReviewSourceType,
)
from app.seed.loader import load_simulated_reviews_for_product
from app.services.recommendation_engine import build_recommendation
from app.services.review_analyzer import (
    analyze_ingested_reviews,
    compute_evidence_confidence,
    get_aspects_for_category,
)
from app.services.review_ingestion import compute_review_hash, detect_review_language

router = APIRouter(prefix="/api/v1/catalog", tags=["catalog"])


def _to_schema(item: CuratedProduct) -> CuratedProductSchema:
    return CuratedProductSchema(
        id=item.id,
        brand=item.brand,
        model=item.model,
        variant=item.variant,
        category=item.category,
        subcategory=item.subcategory,
        manufacturer_url=item.manufacturer_url,
        flipkart_pid=item.flipkart_pid,
        flipkart_url=item.flipkart_url,
        amazon_asin=item.amazon_asin,
        amazon_url=item.amazon_url,
        specifications=item.specifications or {},
        source_urls=list(item.source_urls or []),
        image_references=list(item.image_references or []),
        alternative_product_ids=list(item.alternative_product_ids or []),
        video_references=[
            CuratedVideoReferenceSchema(
                video_id=v.video_id,
                title=v.title,
                channel=v.channel,
                url=v.url,
                video_category=v.video_category,
                verified_at=v.verified_at,
            )
            for v in item.video_references
        ],
        provenance_label=item.provenance_label,
        verification_status=item.verification_status,
        last_verified_at=item.last_verified_at,
    )


@router.get("", response_model=CuratedCatalogListResponse)
def list_curated_catalog(
    category: Optional[str] = Query(default=None, max_length=64),
    db: Session = Depends(get_db),
) -> CuratedCatalogListResponse:
    """List curated products with verified specifications and provenance."""
    stmt = select(CuratedProduct).options(selectinload(CuratedProduct.video_references))
    if category:
        stmt = stmt.where(CuratedProduct.category.ilike(category.strip()))
    items = db.execute(stmt.order_by(CuratedProduct.category.asc(), CuratedProduct.brand.asc())).scalars().all()
    return CuratedCatalogListResponse(products=[_to_schema(i) for i in items], total=len(items))


@router.get("/{product_id}", response_model=CuratedProductSchema)
def get_curated_product(product_id: str, db: Session = Depends(get_db)) -> CuratedProductSchema:
    """Retrieve a single curated product by its internal ID."""
    stmt = (
        select(CuratedProduct)
        .options(selectinload(CuratedProduct.video_references))
        .where(CuratedProduct.id == product_id)
    )
    item = db.execute(stmt).scalar_one_or_none()
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "curated_product_not_found", "message": f"Curated product '{product_id}' not found."},
        )
    return _to_schema(item)


@router.get("/{product_id}/intelligence", response_model=ProductIntelligenceResponse)
def get_curated_product_intelligence(
    product_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ProductIntelligenceResponse:
    """
    Compute product-specific review intelligence for a curated catalogue product
    using its clearly labelled SIMULATED_TEST_REVIEWS prototype dataset.
    """
    item = db.execute(select(CuratedProduct).where(CuratedProduct.id == product_id)).scalar_one_or_none()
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
                "message": "Amazon analysis/recommendation scoring requires written approval (AMAZON_ANALYSIS_APPROVED=true).",
            },
        )

    raw_simulated = load_simulated_reviews_for_product(item.id)
    now_utc = datetime.now(timezone.utc)
    records = [
        IngestedReviewRecord(
            id=entry["id"],
            original_text=entry["text"],
            review_hash=compute_review_hash(entry["text"]),
            language=detect_review_language(entry["text"]),
            rating=None,
            review_date=None,
            verified_purchase=None,
            reviewer_label=None,
            source_type=ReviewSourceType.SIMULATED_TEST_REVIEWS.value,
            source_label="SIMULATED_TEST_REVIEWS",
            ingested_at=now_utc,
        )
        for entry in raw_simulated
        if isinstance(entry.get("text"), str) and entry["text"].strip()
    ]

    _, insights, _rating_dist, aspect_findings, themes = analyze_ingested_reviews(
        records,
        category=item.category,
        source_type=ReviewSourceType.SIMULATED_TEST_REVIEWS.value,
        source_label="SIMULATED_TEST_REVIEWS",
    )

    category_aspects = get_aspects_for_category(item.category)
    ev_conf, conf_exp = compute_evidence_confidence(
        review_count=len(records),
        aspects_covered=len(aspect_findings),
        total_category_aspects=len(category_aspects),
        source_type=ReviewSourceType.SIMULATED_TEST_REVIEWS.value,
    )

    complaint_severity = {
        th.label: th.severity
        for th in themes
        if th.theme_type == "recurring_complaint" and th.severity
    }

    recommendation = build_recommendation(
        catalog_available=True,
        catalog_detail=f"{item.provenance_label} + SIMULATED_TEST_REVIEWS",
        review_insights=insights,
        is_simulated=True,
    )

    return ProductIntelligenceResponse(
        product_id=item.id,
        brand=item.brand,
        model=item.model,
        variant=item.variant,
        category=item.category,
        data_source_label="SIMULATED_TEST_REVIEWS",
        is_simulated=True,
        provenance_notes=(
            "Product specifications are manufacturer-verified (VERIFIED_PRODUCT_INFORMATION); "
            "review insights below are derived exclusively from SIMULATED_TEST_REVIEWS for prototype testing "
            "and must not be presented as real customer feedback."
        ),
        total_analyzed_reviews=len(records),
        evidence_confidence=ev_conf,
        confidence_calibrated=False,
        confidence_explanation=conf_exp,
        complaint_severity=complaint_severity,
        strengths=insights.pros,
        weaknesses=insights.cons,
        recurring_issues=insights.recurring_concerns,
        aspect_findings=aspect_findings,
        themes=themes,
        review_insights=insights,
        recommendation=recommendation,
    )
