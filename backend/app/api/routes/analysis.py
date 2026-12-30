"""User-provided review ingestion, analysis, and recommendation refresh endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.base import get_db
from app.schemas.product import PriceSummary, ReviewAnalysisRequest, ReviewAnalysisResponse
from app.schemas.review import ReviewIngestAndAnalyzeResponse, ReviewIngestRequest, ReviewSourceType
from app.services.recommendation_engine import build_recommendation
from app.services.review_analyzer import (
    ANALYSIS_VERSION,
    MODEL_NAME,
    analyze_ingested_reviews,
    analyze_user_reviews,
    compute_evidence_confidence,
    get_aspects_for_category,
)
from app.services.review_ingestion import ingest_reviews

router = APIRouter(prefix="/api/v1/products", tags=["analysis"])


@router.post("/ingest-reviews", response_model=ReviewIngestAndAnalyzeResponse)
def ingest_and_analyze_reviews_endpoint(
    payload: ReviewIngestRequest,
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> ReviewIngestAndAnalyzeResponse:
    """
    Ingest, validate, deduplicate, and analyze user-provided or authorized customer reviews.

    Strictly enforces Amazon analysis permission gating and never scrapes or fabricates reviews.
    """
    if payload.marketplace_code == "amazon_in" and not settings.amazon_analysis_approved:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "analysis_permission_required",
                "message": (
                    "Amazon analysis/recommendation scoring requires written approval "
                    "(AMAZON_ANALYSIS_APPROVED=true)."
                ),
            },
        )

    if "flipkart_affiliate" in payload.source_label.lower():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "invalid_review_source",
                "message": "Flipkart Affiliate API product catalog data cannot be ingested as customer reviews.",
            },
        )

    try:
        records, duplicate_count, skipped_count, listing_id = ingest_reviews(payload, db=db)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "invalid_review_input", "message": str(exc)},
        ) from exc

    run_id, insights, rating_dist, aspect_findings, themes = analyze_ingested_reviews(
        records,
        db=db if records else None,
        listing_id=listing_id,
        marketplace_code=payload.marketplace_code,
        external_product_id=payload.external_product_id,
        source_type=payload.source_type.value,
        source_label=payload.source_label,
    )

    recommendation = build_recommendation(
        catalog_available=listing_id is not None,
        catalog_detail="Linked product listing" if listing_id is not None else "User-submitted reviews only",
        review_insights=insights,
    )

    is_simulated = payload.source_type == ReviewSourceType.SIMULATED_TEST_REVIEWS
    data_source_label = (
        "SIMULATED_TEST_REVIEWS"
        if is_simulated
        else (
            "LICENSED_REVIEW_DATA"
            if payload.source_type in (ReviewSourceType.AUTHORIZED_API, ReviewSourceType.LICENSED_DATASET)
            else "USER_PROVIDED_REVIEWS"
        )
    )
    complaint_severity = {
        th.label: th.severity
        for th in themes
        if th.theme_type == "recurring_complaint" and th.severity
    }
    ev_conf, conf_exp = compute_evidence_confidence(
        review_count=len(records),
        aspects_covered=len(aspect_findings),
        total_category_aspects=len(get_aspects_for_category(None)),
        source_type=payload.source_type.value,
    )

    return ReviewIngestAndAnalyzeResponse(
        analysis_run_id=run_id,
        analysis_version=ANALYSIS_VERSION,
        model_name=MODEL_NAME,
        data_source_label=data_source_label,
        is_simulated=is_simulated,
        ingested_count=len(records),
        duplicate_count=duplicate_count,
        skipped_count=skipped_count,
        evidence_confidence=ev_conf,
        confidence_calibrated=False,
        confidence_explanation=conf_exp,
        complaint_severity=complaint_severity,
        ingested_reviews=records,
        review_insights=insights,
        rating_distribution=rating_dist,
        aspect_findings=aspect_findings,
        themes=themes,
        recommendation=recommendation,
    )


@router.post("/analyze-reviews", response_model=ReviewAnalysisResponse)
def analyze_reviews_endpoint(
    payload: ReviewAnalysisRequest,
    settings: Settings = Depends(get_settings),
) -> ReviewAnalysisResponse:
    """
    Analyze user-provided review text and compute an updated explainable recommendation.

    Does not scrape marketplace review pages and enforces Amazon analysis permission gating.
    """
    if payload.marketplace_code == "amazon_in" and not settings.amazon_analysis_approved:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "analysis_permission_required",
                "message": (
                    "Amazon analysis/recommendation scoring requires written approval "
                    "(AMAZON_ANALYSIS_APPROVED=true)."
                ),
            },
        )

    review_insights = analyze_user_reviews(
        reviews=payload.reviews,
        raw_text=payload.raw_text,
        source_label=payload.source_label,
    )

    price_summary = None
    if payload.latest_price is not None and payload.min_observed_price is not None and payload.max_observed_price is not None:
        price_summary = PriceSummary(
            observation_count=2 if payload.min_observed_price != payload.max_observed_price else 1,
            latest_price=payload.latest_price,
            min_price=payload.min_observed_price,
            max_price=payload.max_observed_price,
            sufficient_history=payload.min_observed_price != payload.max_observed_price,
        )

    recommendation = build_recommendation(
        catalog_available=payload.latest_price is not None,
        catalog_detail="Caller-provided snapshot" if payload.latest_price is not None else "Not supplied",
        in_stock=payload.in_stock,
        price_summary=price_summary,
        review_insights=review_insights,
    )

    return ReviewAnalysisResponse(
        review_insights=review_insights,
        recommendation=recommendation,
    )
