"""Transparent, category-aware 0-100 product quality scoring & preference weighting."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from app.models.catalog import CuratedProduct
from app.schemas.intelligence import (
    AspectScoreItem,
    ProductQualityScoreResponse,
    ScoreBreakdown,
)
from app.schemas.review import IngestedReviewRecord, ReviewSourceType
from app.seed.loader import load_simulated_reviews_for_product
from app.services.review_analyzer import (
    analyze_ingested_reviews,
    compute_evidence_confidence,
    get_aspects_for_category,
)
from app.services.review_ingestion import compute_review_hash, detect_review_language

CATEGORY_DEFAULT_WEIGHTS: Dict[str, Dict[str, float]] = {
    "Smartphones": {
        "Battery": 0.20,
        "Performance": 0.16,
        "Camera": 0.16,
        "Display": 0.14,
        "Software": 0.12,
        "Charging": 0.08,
        "Heating": 0.07,
        "Build Quality": 0.07,
    },
    "Monitors": {
        "Display Quality": 0.22,
        "Refresh Rate": 0.18,
        "Colour Accuracy": 0.16,
        "Response Time": 0.14,
        "Brightness": 0.12,
        "Ergonomics": 0.10,
        "Connectivity": 0.08,
    },
    "Headphones": {
        "Sound Quality": 0.24,
        "ANC": 0.18,
        "Comfort": 0.16,
        "Battery": 0.14,
        "Microphone": 0.10,
        "Connectivity": 0.10,
        "Durability": 0.08,
    },
}

_PRIORITY_OVERRIDES: Dict[str, Dict[str, Dict[str, float]]] = {
    "Smartphones": {
        "battery": {"Battery": 0.40, "Charging": 0.20, "Performance": 0.10, "Display": 0.10},
        "camera": {"Camera": 0.42, "Display": 0.15, "Software": 0.12},
        "performance": {"Performance": 0.35, "Heating": 0.20, "Display": 0.15, "Battery": 0.12},
        "value": {"Battery": 0.20, "Display": 0.18, "Performance": 0.18, "Software": 0.15},
    },
    "Monitors": {
        "gaming": {"Refresh Rate": 0.35, "Response Time": 0.30, "Display Quality": 0.15, "Brightness": 0.10},
        "office": {"Display Quality": 0.28, "Ergonomics": 0.24, "Connectivity": 0.20, "Brightness": 0.14},
        "editing": {"Colour Accuracy": 0.38, "Display Quality": 0.28, "Brightness": 0.16},
        "value": {"Display Quality": 0.25, "Refresh Rate": 0.20, "Connectivity": 0.15},
    },
    "Headphones": {
        "anc": {"ANC": 0.42, "Sound Quality": 0.22, "Comfort": 0.15},
        "comfort": {"Comfort": 0.42, "Durability": 0.18, "Sound Quality": 0.16},
        "battery": {"Battery": 0.40, "Connectivity": 0.20, "Sound Quality": 0.16},
        "calls": {"Microphone": 0.40, "Connectivity": 0.22, "ANC": 0.18},
        "value": {"Sound Quality": 0.26, "Battery": 0.20, "Comfort": 0.20, "Durability": 0.16},
    },
}

_SEVERITY_PENALTIES: Dict[str, float] = {
    "critical": 6.0,
    "high": 3.5,
    "medium": 1.5,
    "low": 0.5,
}


def resolve_category_weights(
    category: str,
    priority: str = "overall",
    custom_weights: Optional[Dict[str, float]] = None,
) -> Dict[str, float]:
    """Return normalized aspect weights (summing to 1.0) for a category and priority."""
    base = dict(CATEGORY_DEFAULT_WEIGHTS.get(category) or {k: 1.0 for k in get_aspects_for_category(category)})

    prio_key = (priority or "overall").strip().lower()
    if prio_key != "overall" and category in _PRIORITY_OVERRIDES:
        overrides = _PRIORITY_OVERRIDES[category].get(prio_key)
        if overrides:
            for k, v in overrides.items():
                if k in base:
                    base[k] = v

    if custom_weights:
        for k, v in custom_weights.items():
            if k in base and v >= 0:
                base[k] = float(v)

    total = sum(base.values())
    if total <= 0:
        equal = round(1.0 / max(1, len(base)), 4)
        return {k: equal for k in base}
    return {k: round(v / total, 4) for k, v in base.items()}


def score_curated_product(
    product: CuratedProduct,
    *,
    priority: str = "overall",
    custom_weights: Optional[Dict[str, float]] = None,
    override_reviews: Optional[List[IngestedReviewRecord]] = None,
    source_type: str = ReviewSourceType.SIMULATED_TEST_REVIEWS.value,
    data_source_label: str = "SIMULATED_TEST_REVIEWS",
) -> ProductQualityScoreResponse:
    """
    Compute a deterministic, explainable 0-100 quality score for a curated product.

    Product quality score and evidence confidence are strictly separated.
    """
    if override_reviews is not None:
        records = override_reviews
        is_simulated = source_type == ReviewSourceType.SIMULATED_TEST_REVIEWS.value
    else:
        raw_sim = load_simulated_reviews_for_product(product.id)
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
            for entry in raw_sim
            if isinstance(entry.get("text"), str) and entry["text"].strip()
        ]
        is_simulated = True
        source_type = ReviewSourceType.SIMULATED_TEST_REVIEWS.value
        data_source_label = "SIMULATED_TEST_REVIEWS"

    _, insights, _rating_dist, aspect_findings, themes = analyze_ingested_reviews(
        records,
        category=product.category,
        source_type=source_type,
        source_label=data_source_label,
    )

    weights = resolve_category_weights(product.category, priority=priority, custom_weights=custom_weights)
    finding_map = {af.aspect_name: af for af in aspect_findings}

    aspect_scores: List[AspectScoreItem] = []
    weighted_sum = 0.0
    covered_weight = 0.0
    covered_count = 0

    for aspect_name, weight in weights.items():
        finding = finding_map.get(aspect_name)
        if finding is None or finding.mention_count == 0:
            aspect_scores.append(
                AspectScoreItem(
                    aspect_name=aspect_name,
                    score=None,
                    weight=weight,
                    status="no_evidence",
                    explanation=f"No mentions of {aspect_name} in analyzed reviews.",
                )
            )
            continue

        pos = finding.positive_mentions
        neg = finding.negative_mentions
        total = finding.mention_count
        raw_aspect = 50.0 + 50.0 * ((pos - neg) / total)
        clamped = round(max(0.0, min(100.0, raw_aspect)), 2)

        weighted_sum += clamped * weight
        covered_weight += weight
        covered_count += 1

        aspect_scores.append(
            AspectScoreItem(
                aspect_name=aspect_name,
                score=clamped,
                weight=weight,
                positive_mentions=pos,
                negative_mentions=neg,
                neutral_mentions=finding.neutral_mentions,
                status="scored",
                explanation=f"{pos} positive, {neg} negative, {finding.neutral_mentions} neutral mention(s) -> {clamped:.1f}/100.",
            )
        )

    complaint_severity = {
        th.label: th.severity
        for th in themes
        if th.theme_type == "recurring_complaint" and th.severity
    }
    severity_penalty = min(
        25.0,
        round(sum(_SEVERITY_PENALTIES.get(sev, 0.0) for sev in complaint_severity.values()), 2),
    )

    ev_conf, conf_exp = compute_evidence_confidence(
        review_count=len(records),
        aspects_covered=covered_count,
        total_category_aspects=len(weights),
        source_type=source_type,
    )

    if len(records) < 2 or covered_count < 2 or covered_weight <= 0:
        weighted_avg = None
        overall_score = None
        formula_summary = (
            "Insufficient evidence: fewer than 2 reviews or fewer than 2 covered aspects; "
            "no overall quality score generated."
        )
    else:
        weighted_avg = round(weighted_sum / covered_weight, 2)
        overall_score = round(max(0.0, min(100.0, weighted_avg - severity_penalty)), 2)
        formula_summary = (
            f"weighted_aspect_score ({weighted_avg:.2f}) - severity_penalty ({severity_penalty:.2f}) "
            f"= {overall_score:.2f} / 100."
        )

    limitations = [
        "Product quality score (0-100) reflects sentiment balance and complaint severity, while evidence confidence (0-1) reflects sample size, aspect coverage, and source type.",
        "Confidence is uncalibrated (confidence_calibrated=false) pending human evaluation.",
    ]
    if is_simulated:
        limitations.insert(
            0,
            "SIMULATED_TEST_REVIEWS: This score is computed from deterministic prototype test reviews and must not be treated as live customer consensus.",
        )

    return ProductQualityScoreResponse(
        product_id=product.id,
        brand=product.brand,
        model=product.model,
        variant=product.variant,
        category=product.category,
        subcategory=product.subcategory,
        overall_quality_score=overall_score,
        evidence_confidence=ev_conf,
        confidence_calibrated=False,
        confidence_explanation=conf_exp,
        data_source_label=data_source_label,
        is_simulated=is_simulated,
        total_analyzed_reviews=len(records),
        score_breakdown=ScoreBreakdown(
            weighted_aspect_score=weighted_avg,
            severity_penalty=severity_penalty,
            covered_aspects=covered_count,
            total_category_aspects=len(weights),
            formula_summary=formula_summary,
        ),
        aspect_scores=aspect_scores,
        strengths=insights.pros,
        weaknesses=insights.cons,
        recurring_complaints=insights.recurring_concerns,
        complaint_severity=complaint_severity,
        limitations=limitations,
    )
