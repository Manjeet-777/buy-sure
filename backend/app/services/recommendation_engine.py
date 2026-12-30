"""Explainable recommendation engine backed strictly by available, permitted evidence."""

from __future__ import annotations

from decimal import Decimal
from typing import List, Optional

from app.schemas.product import (
    BackendRecommendation,
    EvidenceCoverageItem,
    PriceSummary,
    ReviewInsightsPayload,
)


def build_recommendation(
    *,
    catalog_available: bool,
    catalog_detail: str = "Unavailable",
    in_stock: Optional[bool] = None,
    price_summary: Optional[PriceSummary] = None,
    review_insights: Optional[ReviewInsightsPayload] = None,
    video_count: int = 0,
    analysis_gated_reason: Optional[str] = None,
    is_simulated: bool = False,
) -> BackendRecommendation:
    """
    Generate an explainable BUY, WAIT, or INSUFFICIENT DATA recommendation.

    Never fabricates missing evidence or confidence scores.
    """
    has_price_history = bool(price_summary and price_summary.sufficient_history and price_summary.latest_price is not None)
    has_reviews = bool(review_insights and review_insights.review_count > 0)

    coverage = [
        EvidenceCoverageItem(source="Catalog metadata", available=catalog_available, detail=catalog_detail),
        EvidenceCoverageItem(
            source="Observed price history",
            available=has_price_history,
            detail=(
                f"{price_summary.observation_count} snapshots"
                if price_summary and price_summary.observation_count > 0
                else "No observations yet"
            ),
        ),
        EvidenceCoverageItem(
            source="Customer reviews",
            available=has_reviews,
            detail=(
                f"{review_insights.review_count} {review_insights.source_label.lower()} review(s)"
                if has_reviews and review_insights
                else "No reviews provided"
            ),
        ),
        EvidenceCoverageItem(
            source="Video transcripts",
            available=video_count > 0,
            detail=f"{video_count} video(s)" if video_count > 0 else "Not connected",
        ),
    ]

    limitations = [
        "BuySure only uses available, permitted evidence and never fabricates confidence scores or missing data.",
        "Recommendations are informational and do not guarantee product quality, pricing, or seller fulfillment.",
    ]

    if analysis_gated_reason:
        return BackendRecommendation(
            decision="INSUFFICIENT DATA",
            explanation=analysis_gated_reason,
            reasons=["Automated recommendation scoring is gated pending marketplace content approval."],
            confidence=None,
            confidence_calibrated=False,
            evidence_coverage=coverage,
            limitations=[analysis_gated_reason, *limitations],
        )

    if in_stock is False:
        return BackendRecommendation(
            decision="WAIT",
            explanation="This product is currently reported as out of stock.",
            reasons=["Marketplace reported in_stock = false."],
            confidence=None,
            confidence_calibrated=False,
            evidence_coverage=coverage,
            limitations=limitations,
        )

    if not has_price_history and not has_reviews:
        return BackendRecommendation(
            decision="INSUFFICIENT DATA",
            explanation=(
                "There is not enough permitted evidence yet to issue a BUY or WAIT recommendation. "
                "Paste customer reviews below or check back after BuySure collects multiple price observations."
            ),
            reasons=["Neither multi-point price history nor customer review evidence is available."],
            confidence=None,
            confidence_calibrated=False,
            evidence_coverage=coverage,
            limitations=limitations,
        )

    reasons: List[str] = []
    score = 0

    if has_price_history and price_summary and price_summary.latest_price is not None and price_summary.min_price is not None and price_summary.max_price is not None:
        latest = price_summary.latest_price
        low = price_summary.min_price
        high = price_summary.max_price
        span = high - low
        if span == Decimal("0"):
            reasons.append(f"Observed price has remained steady at {price_summary.currency} {latest}.")
        else:
            ratio = float((latest - low) / span)
            if ratio <= 0.25:
                score += 1
                reasons.append(
                    f"Latest observed price ({price_summary.currency} {latest}) is near the observed low ({low})."
                )
            elif ratio >= 0.75:
                score -= 1
                reasons.append(
                    f"Latest observed price ({price_summary.currency} {latest}) is near the observed high ({high})."
                )
            else:
                reasons.append(
                    f"Latest observed price ({price_summary.currency} {latest}) sits between observed low ({low}) and high ({high})."
                )

    if has_reviews and review_insights and review_insights.sentiment_score is not None:
        sc = review_insights.sentiment_score
        if sc >= 0.2:
            score += 1
            reasons.append(
                f"Submitted reviews show positive sentiment ({review_insights.positive_count}/{review_insights.review_count} positive)."
            )
        elif sc <= -0.2:
            score -= 1
            reasons.append(
                f"Submitted reviews show negative sentiment ({review_insights.negative_count}/{review_insights.review_count} negative)."
            )
        else:
            reasons.append(
                f"Submitted reviews are mixed ({review_insights.positive_count} positive, {review_insights.negative_count} negative)."
            )
        if review_insights.recurring_concerns:
            reasons.append(f"Top concern: {review_insights.recurring_concerns[0]}")

    if score >= 1:
        if is_simulated and review_insights and review_insights.review_count < 10:
            decision = "INSUFFICIENT DATA"
            explanation = (
                "Simulated prototype reviews lean positive, but BuySure never issues a strong BUY "
                "recommendation from a small simulated sample without live pricing and larger real review coverage."
            )
            reasons.append("Safeguard: small SIMULATED_TEST_REVIEWS sample (<10 reviews) cannot trigger BUY.")
        else:
            decision = "BUY"
            explanation = "Available evidence leans positive based on the observed signals below."
    elif score <= -1:
        decision = "WAIT"
        explanation = "Available evidence suggests waiting due to pricing position or review concerns."
    else:
        decision = "WAIT" if has_reviews or has_price_history else "INSUFFICIENT DATA"
        explanation = "Available signals are mixed or neutral; consider monitoring price or reading more reviews."

    return BackendRecommendation(
        decision=decision,
        explanation=explanation,
        reasons=reasons,
        confidence=None,
        confidence_calibrated=False,
        evidence_coverage=coverage,
        limitations=limitations,
    )
