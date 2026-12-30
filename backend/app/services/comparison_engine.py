"""Deterministic Smart Product Comparison, Preference Recommendation, and Alternatives Engine."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.catalog import CuratedProduct
from app.schemas.intelligence import (
    AlternativeProductItem,
    AspectComparisonRow,
    ComparisonProductSummary,
    PreferenceRecommendRequest,
    PreferenceRecommendResponse,
    ProductAlternativesResponse,
    ProductComparisonResponse,
    ProductQualityScoreResponse,
    RecommendedProductItem,
)
from app.services.intelligence_scoring import resolve_category_weights, score_curated_product


class CatalogLookupError(Exception):
    """Domain error mapped to clean HTTP status codes by intelligence routes."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def _check_amazon_gate(products: Sequence[CuratedProduct], settings: Settings) -> None:
    for item in products:
        if item.amazon_asin and not settings.amazon_analysis_approved:
            raise CatalogLookupError(
                403,
                "analysis_permission_required",
                "Amazon analysis/comparison requires written approval (AMAZON_ANALYSIS_APPROVED=true).",
            )


def _derive_best_use_case(product: CuratedProduct, score: ProductQualityScoreResponse) -> str:
    top_aspects = sorted(
        [a for a in score.aspect_scores if a.score is not None],
        key=lambda a: a.score or 0.0,
        reverse=True,
    )
    if top_aspects:
        top_names = ", ".join(a.aspect_name for a in top_aspects[:2])
        return f"{product.subcategory} — strongest in {top_names}."
    return product.subcategory


def compare_curated_products(
    db: Session,
    product_ids: Sequence[str],
    settings: Settings,
    *,
    custom_weights: Optional[Dict[str, float]] = None,
) -> ProductComparisonResponse:
    """Compare 2 or 3 curated products within the same category deterministically."""
    ordered_ids: List[str] = []
    for pid in product_ids:
        cleaned = pid.strip()
        if cleaned and cleaned not in ordered_ids:
            ordered_ids.append(cleaned)

    if len(ordered_ids) < 2 or len(ordered_ids) > 3:
        raise CatalogLookupError(422, "invalid_comparison_count", "Compare 2 or 3 distinct curated products.")

    products_by_id: Dict[str, CuratedProduct] = {}
    for pid in ordered_ids:
        item = db.get(CuratedProduct, pid)
        if item is None:
            raise CatalogLookupError(404, "curated_product_not_found", f"Curated product '{pid}' not found.")
        products_by_id[pid] = item

    ordered_products = [products_by_id[pid] for pid in ordered_ids]
    categories = {p.category for p in ordered_products}
    if len(categories) > 1:
        raise CatalogLookupError(
            400,
            "category_mismatch",
            f"Cannot compare products across different categories: {', '.join(sorted(categories))}.",
        )

    _check_amazon_gate(ordered_products, settings)
    category = ordered_products[0].category

    scores = [
        score_curated_product(p, custom_weights=custom_weights)
        for p in ordered_products
    ]

    summaries: List[ComparisonProductSummary] = []
    aspect_names: List[str] = []
    for prod, sc in zip(ordered_products, scores):
        for asp in sc.aspect_scores:
            if asp.aspect_name not in aspect_names:
                aspect_names.append(asp.aspect_name)
        summaries.append(
            ComparisonProductSummary(
                product_id=prod.id,
                brand=prod.brand,
                model=prod.model,
                variant=prod.variant,
                subcategory=prod.subcategory,
                overall_quality_score=sc.overall_quality_score,
                evidence_confidence=sc.evidence_confidence,
                data_source_label=sc.data_source_label,
                is_simulated=sc.is_simulated,
                specifications=prod.specifications or {},
                strengths=sc.strengths,
                weaknesses=sc.weaknesses,
                recurring_complaints=sc.recurring_complaints,
                complaint_severity=sc.complaint_severity,
                best_use_case=_derive_best_use_case(prod, sc),
            )
        )

    aspect_rows: List[AspectComparisonRow] = []
    trade_offs: List[str] = []
    for asp_name in aspect_names:
        scores_map: Dict[str, Optional[float]] = {}
        for sc in scores:
            match = next((a for a in sc.aspect_scores if a.aspect_name == asp_name), None)
            scores_map[sc.product_id] = match.score if match else None

        valid_entries = [(pid, val) for pid, val in scores_map.items() if val is not None]
        best_pid: Optional[str] = None
        if valid_entries:
            valid_entries.sort(key=lambda pair: (-pair[1], pair[0]))
            if len(valid_entries) == 1 or valid_entries[0][1] > valid_entries[1][1]:
                best_pid = valid_entries[0][0]
            if len(valid_entries) >= 2 and (valid_entries[0][1] - valid_entries[-1][1]) >= 15.0:
                high_p = products_by_id[valid_entries[0][0]]
                low_p = products_by_id[valid_entries[-1][0]]
                trade_offs.append(
                    f"{asp_name}: {high_p.model} ({valid_entries[0][1]:.0f}/100) outperforms "
                    f"{low_p.model} ({valid_entries[-1][1]:.0f}/100)."
                )

        aspect_rows.append(
            AspectComparisonRow(
                aspect_name=asp_name,
                scores_by_product=scores_map,
                best_product_id=best_pid,
            )
        )

    scored_candidates = [s for s in scores if s.overall_quality_score is not None]
    best_overall_id: Optional[str] = None
    best_reason = "Insufficient review evidence across compared products to declare an overall winner."
    if scored_candidates:
        scored_candidates.sort(key=lambda s: (-(s.overall_quality_score or 0.0), s.product_id))
        top = scored_candidates[0]
        if len(scored_candidates) == 1 or (top.overall_quality_score or 0.0) > (scored_candidates[1].overall_quality_score or 0.0):
            best_overall_id = top.product_id
            best_reason = (
                f"{top.brand} {top.model} leads with {top.overall_quality_score:.2f}/100 "
                f"(evidence confidence {top.evidence_confidence:.2f}, {top.data_source_label})."
            )
        else:
            best_reason = "Compared products are tied on overall quality score; choose based on aspect trade-offs."

    if not trade_offs:
        trade_offs.append("Compared products have similar sentiment profiles across shared aspects.")

    return ProductComparisonResponse(
        category=category,
        data_source_label=scores[0].data_source_label,
        is_simulated=all(s.is_simulated for s in scores),
        products=summaries,
        aspect_comparison=aspect_rows,
        key_trade_offs=trade_offs,
        best_overall_product_id=best_overall_id,
        best_overall_reason=best_reason,
        limitations=[
            "Comparison uses SIMULATED_TEST_REVIEWS prototype datasets where live marketplace reviews are unavailable.",
            "Marketplace prices and historical price trends are omitted unless verified via an authorized live API.",
        ],
    )


def recommend_by_preference(
    db: Session,
    request: PreferenceRecommendRequest,
    settings: Settings,
) -> PreferenceRecommendResponse:
    """Rank curated products in a category according to user priority and custom weights."""
    items = (
        db.execute(
            select(CuratedProduct)
            .where(CuratedProduct.category.ilike(request.category.strip()))
            .order_by(CuratedProduct.id.asc())
        )
        .scalars()
        .all()
    )
    if not items:
        raise CatalogLookupError(
            404,
            "category_not_found",
            f"No curated products found for category '{request.category}'.",
        )

    _check_amazon_gate(items, settings)
    canonical_category = items[0].category
    weights_used = resolve_category_weights(
        canonical_category,
        priority=request.priority,
        custom_weights=request.custom_weights,
    )

    ranked: List[RecommendedProductItem] = []
    for prod in items:
        sc = score_curated_product(
            prod,
            priority=request.priority,
            custom_weights=request.custom_weights,
        )
        reasons: List[str] = []
        top_weighted = sorted(
            [a for a in sc.aspect_scores if a.score is not None],
            key=lambda a: (a.score or 0.0) * a.weight,
            reverse=True,
        )
        for asp in top_weighted[:2]:
            reasons.append(f"{asp.aspect_name}: {asp.score:.0f}/100 (weight {asp.weight:.2f})")
        if sc.strengths:
            reasons.append(sc.strengths[0])

        ranked.append(
            RecommendedProductItem(
                product_id=prod.id,
                brand=prod.brand,
                model=prod.model,
                variant=prod.variant,
                preference_score=sc.overall_quality_score,
                overall_quality_score=sc.overall_quality_score,
                evidence_confidence=sc.evidence_confidence,
                data_source_label=sc.data_source_label,
                is_simulated=sc.is_simulated,
                reasons=reasons,
                trade_offs=sc.weaknesses[:2],
            )
        )

    eligible = [
        r
        for r in ranked
        if r.preference_score is not None and r.evidence_confidence >= request.min_confidence
    ]
    eligible.sort(key=lambda r: (-(r.preference_score or 0.0), r.product_id))
    ineligible = [r for r in ranked if r not in eligible]
    ordered_ranked = eligible + ineligible

    if not eligible:
        return PreferenceRecommendResponse(
            category=canonical_category,
            priority=request.priority,
            decision="INSUFFICIENT_EVIDENCE",
            recommended_product_id=None,
            explanation=(
                f"No {canonical_category} product met the minimum evidence confidence threshold "
                f"({request.min_confidence:.2f}) with sufficient scored aspects."
            ),
            weights_used=weights_used,
            ranked_products=ordered_ranked,
            limitations=[
                "BuySure refuses to invent a winner when available evidence falls below the requested confidence threshold.",
                "SIMULATED_TEST_REVIEWS are capped at 0.45 evidence confidence.",
            ],
        )

    winner = eligible[0]
    return PreferenceRecommendResponse(
        category=canonical_category,
        priority=request.priority,
        decision="RECOMMENDED",
        recommended_product_id=winner.product_id,
        explanation=(
            f"Best {canonical_category} match for priority '{request.priority}': "
            f"{winner.brand} {winner.model} ({winner.preference_score:.2f}/100, "
            f"evidence confidence {winner.evidence_confidence:.2f})."
        ),
        weights_used=weights_used,
        ranked_products=ordered_ranked,
        limitations=[
            "Scores are derived from SIMULATED_TEST_REVIEWS and manufacturer-verified specs; live pricing is not included.",
            "Evidence confidence is uncalibrated (confidence_calibrated=false).",
        ],
    )


def _compute_spec_similarity(base: CuratedProduct, other: CuratedProduct) -> Tuple[float, List[str]]:
    base_specs = base.specifications if isinstance(base.specifications, dict) else {}
    other_specs = other.specifications if isinstance(other.specifications, dict) else {}
    shared: List[str] = []
    comparable_keys = [k for k in base_specs.keys() if k != "key_specs" and k in other_specs]
    if not comparable_keys:
        return 0.5, []
    matches = 0
    for key in comparable_keys:
        if str(base_specs.get(key)).strip().lower() == str(other_specs.get(key)).strip().lower():
            matches += 1
            shared.append(f"{key}: {other_specs.get(key)}")
    return round(matches / len(comparable_keys), 2), shared


def get_product_alternatives(
    db: Session,
    product_id: str,
    settings: Settings,
    *,
    priority: str = "overall",
) -> ProductAlternativesResponse:
    """Return category-compatible alternatives with spec similarity, review trade-offs, and preference ranking."""
    base_prod = db.get(CuratedProduct, product_id)
    if base_prod is None:
        raise CatalogLookupError(404, "curated_product_not_found", f"Curated product '{product_id}' not found.")

    _check_amazon_gate([base_prod], settings)
    base_score = score_curated_product(base_prod, priority=priority)

    alt_ids = list(base_prod.alternative_product_ids or [])
    alt_products: List[CuratedProduct] = []
    for aid in alt_ids:
        cand = db.get(CuratedProduct, aid)
        if cand is not None and cand.category == base_prod.category and cand.id != base_prod.id:
            alt_products.append(cand)

    _check_amazon_gate(alt_products, settings)

    items: List[AlternativeProductItem] = []
    for alt in alt_products:
        alt_score = score_curated_product(alt, priority=priority)
        sim_score, shared_specs = _compute_spec_similarity(base_prod, alt)

        trade_offs: List[str] = []
        base_map = {a.aspect_name: a.score for a in base_score.aspect_scores if a.score is not None}
        for asp in alt_score.aspect_scores:
            if asp.score is None:
                continue
            b_val = base_map.get(asp.aspect_name)
            if b_val is not None and (asp.score - b_val) >= 10.0:
                trade_offs.append(f"Stronger {asp.aspect_name} ({asp.score:.0f} vs {b_val:.0f})")
            elif b_val is not None and (b_val - asp.score) >= 10.0:
                trade_offs.append(f"Weaker {asp.aspect_name} ({asp.score:.0f} vs {b_val:.0f})")
        if not trade_offs and alt_score.weaknesses:
            trade_offs.append(alt_score.weaknesses[0])

        items.append(
            AlternativeProductItem(
                product_id=alt.id,
                brand=alt.brand,
                model=alt.model,
                variant=alt.variant,
                subcategory=alt.subcategory,
                overall_quality_score=alt_score.overall_quality_score,
                evidence_confidence=alt_score.evidence_confidence,
                spec_similarity_score=sim_score,
                shared_specs=shared_specs,
                trade_offs=trade_offs,
                recommended_for=_derive_best_use_case(alt, alt_score),
            )
        )

    items.sort(key=lambda i: (-(i.overall_quality_score or 0.0), -i.spec_similarity_score, i.product_id))

    return ProductAlternativesResponse(
        product_id=base_prod.id,
        category=base_prod.category,
        priority=priority,
        data_source_label=base_score.data_source_label,
        is_simulated=base_score.is_simulated,
        alternatives=items,
        limitations=[
            "Alternatives are restricted to curated products in the same category.",
            "Review trade-offs use SIMULATED_TEST_REVIEWS prototype datasets.",
        ],
    )
