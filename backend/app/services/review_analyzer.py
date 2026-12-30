"""Multilingual (English, Hindi, Hinglish) Aspect-Based Sentiment & Traceable Review Analyzer."""

from __future__ import annotations

import re
import uuid
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict, List, Optional, Sequence, Tuple

from sqlalchemy.orm import Session

from app.models.review import ReviewAnalysisRun, ReviewAspectFinding, ReviewTheme
from app.schemas.product import ReviewInsightsPayload
from app.schemas.review import (
    AspectFindingResult,
    IngestedReviewRecord,
    RatingDistribution,
    ReviewEvidenceQuote,
    ReviewThemeResult,
)

ANALYSIS_VERSION = "absa-v2.0"
MODEL_NAME = "lexicon-multilingual-v2"

_POSITIVE_WORDS = frozenset(
    {
        # English
        "good", "great", "excellent", "amazing", "awesome", "love", "loved", "best", "nice",
        "fast", "smooth", "solid", "durable", "worth", "value", "crisp", "bright", "clear",
        "sharp", "comfortable", "reliable", "premium", "superb", "happy", "satisfied", "recommend",
        "recommended", "impressive", "sturdy", "clean", "sleek", "responsive", "long-lasting",
        "detailed", "balanced", "punchy", "natural", "decent", "class-leading", "zero",
        # Hinglish (Romanized Hindi)
        "achha", "accha", "achhi", "acchi", "badiya", "badhiya", "sahi", "mast", "zabardast",
        "behtareen", "vasool", "shandar", "kadak", "jhakas", "tez", "pasand",
        # Hindi (Devanagari)
        "अच्छा", "अच्छी", "बढ़िया", "सही", "मस्त", "शानदार", "जबरदस्त", "बेहतरीन", "पसंद", "आरामदायक",
    }
)

_NEGATIVE_WORDS = frozenset(
    {
        # English
        "bad", "poor", "worst", "terrible", "awful", "hate", "hated", "slow", "lag", "lags", "laggy",
        "heating", "overheating", "hot", "drain", "drains", "draining", "broken", "damaged",
        "defective", "issue", "issues", "problem", "problems", "disappointed", "disappointing",
        "overpriced", "expensive", "cheap", "flimsy", "blurry", "dim", "heavy", "noisy", "refund",
        "return", "returned", "stopped", "dead", "weak", "average", "mediocre", "unreliable",
        "scratched", "scratches", "missing", "delay", "delayed", "pathetic", "waste", "fragile",
        "tight", "wobbly", "tinny", "muffled", "cracked", "drops", "bloatware", "ads",
        "inconsistent", "soft", "basic", "limited", "lack", "hard",
        # Hinglish (Romanized Hindi)
        "bekaar", "bekar", "bakwas", "kharab", "kharaab", "faltu", "ghatiya", "dhoka",
        "nakli", "mehnga", "garam", "hang", "barbad", "kam", "dheemi",
        # Hindi (Devanagari)
        "बेकार", "बकवास", "खराब", "घटिया", "फालतू", "महंगा", "धोखा", "नकली", "टूटा", "धीमी", "कम", "समस्या", "दर्द",
    }
)

_HIGH_SEVERITY_WORDS = frozenset(
    {
        "broken", "cracked", "dead", "stopped", "defective", "overheating", "fragile", "damaged",
        "refund", "return", "bloatware", "ads", "drops", "bekaar", "bekar", "kharab", "ghatiya",
        "खराब", "बेकार", "टूटा", "समस्या", "दर्द",
    }
)

_NEGATIONS = frozenset(
    {
        "not", "no", "never", "hardly", "barely", "didn't", "doesn't", "isn't", "wasn't", "won't",
        "nahi", "nhi", "mat", "na", "नहीं", "मत",
    }
)

_SMARTPHONE_ASPECTS: Dict[str, tuple[str, ...]] = {
    "Battery": ("battery", "backup", "drain", "drains", "mah", "बैटरी"),
    "Charging": ("charge", "charging", "charger", "watt", "25w", "चार्जिंग", "चार्ज"),
    "Camera": ("camera", "photo", "photos", "video", "selfie", "lens", "stabilization", "कैमरा", "फोटो"),
    "Performance": ("performance", "speed", "fast", "smooth", "lag", "lags", "gaming", "processor", "स्पीड"),
    "Heating": ("heating", "overheating", "hot", "garam", "गर्म"),
    "Display": ("display", "screen", "brightness", "oled", "amoled", "स्क्रीन", "डिस्प्ले"),
    "Software": ("software", "bloatware", "ads", "updates", "ui", "os", "सॉफ्टवेयर"),
    "Build Quality": ("build", "quality", "frame", "plastic", "metal", "scratches", "heavy", "क्वालिटी"),
}

_MONITOR_ASPECTS: Dict[str, tuple[str, ...]] = {
    "Display Quality": ("display", "qhd", "wqhd", "sharp", "panel", "ips", "डिस्प्ले"),
    "Refresh Rate": ("refresh", "hz", "144hz", "180hz", "75hz", "60hz", "रिफ्रेश"),
    "Response Time": ("response", "ghosting", "ms", "1ms", "4ms", "5ms"),
    "Brightness": ("brightness", "nits", "dim", "sunlit", "ब्राइटनेस"),
    "Colour Accuracy": ("colour", "color", "srgb", "dci-p3", "calibration"),
    "Ergonomics": ("ergonomics", "stand", "height", "tilt", "wobbly", "vesa"),
    "Connectivity": ("connectivity", "hdmi", "displayport", "vga", "ports", "speakers", "कनेक्टिविटी"),
}

_HEADPHONE_ASPECTS: Dict[str, tuple[str, ...]] = {
    "Sound Quality": ("sound", "audio", "bass", "vocal", "clarity", "detailed", "साउंड"),
    "ANC": ("anc", "noise", "cancelling", "एएनसी"),
    "Comfort": ("comfort", "earcups", "earcup", "on-ear", "clamping", "tight", "pads", "कानों"),
    "Battery": ("battery", "hours", "drains", "बैटरी"),
    "Microphone": ("microphone", "mic", "call", "calls", "muffled", "माइक्रोफोन"),
    "Connectivity": ("connectivity", "bluetooth", "multipoint", "drops"),
    "Durability": ("durability", "hinge", "fragile", "cracked", "plastic", "headband", "बिल्ड"),
}

_DEFAULT_ASPECTS: Dict[str, tuple[str, ...]] = {
    **_SMARTPHONE_ASPECTS,
    "Display Quality": _MONITOR_ASPECTS["Display Quality"],
    "Refresh Rate": _MONITOR_ASPECTS["Refresh Rate"],
    "Response Time": _MONITOR_ASPECTS["Response Time"],
    "Brightness": _MONITOR_ASPECTS["Brightness"],
    "Colour Accuracy": _MONITOR_ASPECTS["Colour Accuracy"],
    "Ergonomics": _MONITOR_ASPECTS["Ergonomics"],
    "Connectivity": tuple(set(_MONITOR_ASPECTS["Connectivity"]) | set(_HEADPHONE_ASPECTS["Connectivity"])),
    "Sound Quality": _HEADPHONE_ASPECTS["Sound Quality"],
    "ANC": _HEADPHONE_ASPECTS["ANC"],
    "Comfort": _HEADPHONE_ASPECTS["Comfort"],
    "Microphone": _HEADPHONE_ASPECTS["Microphone"],
    "Durability": _HEADPHONE_ASPECTS["Durability"],
}


def get_aspects_for_category(category: Optional[str]) -> Dict[str, tuple[str, ...]]:
    """Return category-specific aspect keyword map."""
    if not category:
        return _DEFAULT_ASPECTS
    cat = category.strip().lower()
    if "smartphone" in cat or "mobile" in cat:
        return _SMARTPHONE_ASPECTS
    if "monitor" in cat:
        return _MONITOR_ASPECTS
    if "headphone" in cat or "audio" in cat:
        return _HEADPHONE_ASPECTS
    return _DEFAULT_ASPECTS


def _compute_complaint_severity(
    *,
    neg_count: int,
    total_reviews: int,
    negative_texts: Sequence[str],
) -> str:
    """Compute transparent complaint severity from frequency ratio and severity vocabulary."""
    ratio = neg_count / max(1, total_reviews)
    has_severe_term = any(
        any(term in txt.lower() for term in _HIGH_SEVERITY_WORDS)
        for txt in negative_texts
    )
    if (neg_count >= 3 and ratio >= 0.4) or (has_severe_term and ratio >= 0.35):
        return "critical"
    if neg_count >= 2 and (ratio >= 0.25 or has_severe_term):
        return "high"
    if has_severe_term or ratio >= 0.15:
        return "medium"
    return "low"


def compute_evidence_confidence(
    *,
    review_count: int,
    aspects_covered: int,
    total_category_aspects: int,
    source_type: str,
) -> Tuple[float, str]:
    """
    Transparent, deterministic evidence-confidence score in [0.0, 1.0].

    Formula:
    - volume_factor = min(1.0, review_count / 20)
    - aspect_coverage = min(1.0, aspects_covered / max(1, total_category_aspects))
    - source_multiplier = 1.0 (authorized_api/licensed), 0.75 (user_provided), 0.45 (simulated_test_reviews)
    - score = round(source_multiplier * (0.60 * volume_factor + 0.40 * aspect_coverage), 2)
    """
    if review_count <= 0:
        return 0.0, "No reviews available; evidence confidence is 0.00."

    volume_factor = min(1.0, review_count / 20.0)
    aspect_coverage = min(1.0, aspects_covered / max(1, total_category_aspects))
    if source_type in ("authorized_api", "licensed_dataset"):
        source_mult = 1.0
        source_desc = "authorized/licensed review source (1.00x)"
    elif source_type == "simulated_test_reviews":
        source_mult = 0.45
        source_desc = "SIMULATED_TEST_REVIEWS prototype dataset (capped at 0.45x)"
    else:
        source_mult = 0.75
        source_desc = "user-provided reviews (0.75x)"

    score = round(source_mult * (0.60 * volume_factor + 0.40 * aspect_coverage), 2)
    explanation = (
        f"Evidence confidence {score:.2f} (uncalibrated): based on {review_count} review(s) "
        f"(volume factor {volume_factor:.2f}), {aspects_covered}/{total_category_aspects} category aspects covered "
        f"({aspect_coverage:.2f}), and {source_desc}."
    )
    return score, explanation

# Unicode-aware word/token splitter covering Latin + Devanagari
_TOKEN_RE = re.compile(r"[a-zA-Z0-9'\u0900-\u097F]+")


def _split_reviews(reviews: Sequence[str], raw_text: Optional[str]) -> List[str]:
    cleaned: List[str] = []
    for item in reviews:
        text = item.strip()
        if text:
            cleaned.append(text)
    if raw_text:
        for line in re.split(r"\r?\n+", raw_text):
            text = line.strip()
            if len(text) >= 4:
                cleaned.append(text)
    return cleaned


def _score_tokens(text: str) -> Tuple[float, int, int]:
    """Return `(net_score, pos_hits, neg_hits)` supporting English, Hindi, and Hinglish."""
    tokens = [t.lower() for t in _TOKEN_RE.findall(text)]
    if not tokens:
        return 0.0, 0, 0

    score = 0.0
    pos_hits = 0
    neg_hits = 0
    for idx, token in enumerate(tokens):
        negated = idx > 0 and tokens[idx - 1] in _NEGATIONS
        next_negated = idx + 1 < len(tokens) and tokens[idx + 1] in ("nahi", "nhi", "नहीं")
        is_negated = negated or next_negated
        if token in _POSITIVE_WORDS:
            if is_negated:
                score -= 1.0
                neg_hits += 1
            else:
                score += 1.0
                pos_hits += 1
        elif token in _NEGATIVE_WORDS:
            if is_negated:
                score += 0.5
                pos_hits += 1
            else:
                score -= 1.0
                neg_hits += 1
    return score, pos_hits, neg_hits


def _classify_review_sentiment(net_score: float, pos_hits: int, neg_hits: int) -> str:
    if pos_hits > 0 and neg_hits > 0 and abs(net_score) <= 1.0:
        return "mixed"
    if net_score > 0.25:
        return "positive"
    if net_score < -0.25:
        return "negative"
    return "neutral"


def _excerpt(text: str, max_len: int = 160) -> str:
    compact = re.sub(r"\s+", " ", text.strip())
    if len(compact) <= max_len:
        return compact
    return compact[: max_len - 3].rstrip() + "..."


def _compute_rating_distribution(
    records: Sequence[IngestedReviewRecord],
    overall_sentiment: Optional[float],
) -> RatingDistribution:
    rated = [r.rating for r in records if r.rating is not None]
    if not rated:
        return RatingDistribution(rated_count=0)

    counts_by_star: Dict[str, int] = {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}
    for val in rated:
        bucket = str(min(5, max(1, int(val.to_integral_value()))))
        counts_by_star[bucket] += 1

    avg = (sum(rated) / Decimal(len(rated))).quantize(Decimal("0.01"))
    consistency = "insufficient_data"
    if overall_sentiment is not None:
        if avg >= Decimal("3.8") and overall_sentiment >= 0.15:
            consistency = "consistent_positive"
        elif avg <= Decimal("2.4") and overall_sentiment <= -0.15:
            consistency = "consistent_negative"
        elif (avg >= Decimal("3.8") and overall_sentiment <= -0.15) or (
            avg <= Decimal("2.4") and overall_sentiment >= 0.15
        ):
            consistency = "divergent"
        else:
            consistency = "mixed"

    return RatingDistribution(
        rated_count=len(rated),
        average_rating=avg,
        counts_by_star=counts_by_star,
        rating_consistency=consistency,
    )


def analyze_ingested_reviews(
    records: Sequence[IngestedReviewRecord],
    *,
    db: Optional[Session] = None,
    listing_id: Optional[str] = None,
    marketplace_code: Optional[str] = None,
    external_product_id: Optional[str] = None,
    category: Optional[str] = None,
    source_type: str = "user_provided",
    source_label: str = "User provided",
) -> Tuple[Optional[str], ReviewInsightsPayload, RatingDistribution, List[AspectFindingResult], List[ReviewThemeResult]]:
    """
    Run traceable multilingual ABSA over ingested reviews and optionally persist the analysis run.
    """
    aspect_keywords = get_aspects_for_category(category)

    if not records:
        empty_insights = ReviewInsightsPayload(
            source_label=source_label,
            retrieved_at=datetime.now(timezone.utc),
            review_count=0,
            limitations="No review text was provided. BuySure does not scrape marketplace review pages.",
        )
        return None, empty_insights, RatingDistribution(), [], []

    pos_count = 0
    neg_count = 0
    neu_count = 0
    mixed_count = 0
    total_score = 0.0

    aspect_bucket: Dict[str, List[Tuple[IngestedReviewRecord, str, float]]] = {
        aspect: [] for aspect in aspect_keywords
    }
    concern_counter: Counter[str] = Counter()

    for rec in records:
        sc, p_hits, n_hits = _score_tokens(rec.original_text)
        total_score += sc
        label = _classify_review_sentiment(sc, p_hits, n_hits)
        if label == "positive":
            pos_count += 1
        elif label == "negative":
            neg_count += 1
        elif label == "mixed":
            mixed_count += 1
        else:
            neu_count += 1

        lowered = rec.original_text.lower()
        for aspect, keywords in aspect_keywords.items():
            if any(kw in lowered for kw in keywords):
                aspect_bucket[aspect].append((rec, label, sc))
                if label in ("negative", "mixed") or sc < -0.25:
                    concern_counter[aspect] += 1

    count = len(records)
    sentiment_score = round(max(-1.0, min(1.0, total_score / max(1, count * 2))), 2)
    rating_dist = _compute_rating_distribution(records, sentiment_score)

    aspect_findings: List[AspectFindingResult] = []
    themes: List[ReviewThemeResult] = []
    aspects_summary: Dict[str, str] = {}
    pros: List[str] = []
    cons: List[str] = []

    for aspect, mentions in aspect_bucket.items():
        if not mentions:
            continue
        p_m = sum(1 for _, lbl, _ in mentions if lbl == "positive")
        n_m = sum(1 for _, lbl, _ in mentions if lbl == "negative")
        neu_m = len(mentions) - p_m - n_m
        mean_sc = sum(sc for _, _, sc in mentions) / len(mentions)

        if p_m > 0 and n_m > 0 and abs(mean_sc) <= 0.5:
            asp_sentiment = "mixed"
        elif mean_sc > 0.25:
            asp_sentiment = "positive"
        elif mean_sc < -0.25:
            asp_sentiment = "negative"
        else:
            asp_sentiment = "neutral"

        aspects_summary[aspect] = asp_sentiment
        supporting_ids = [rec.id for rec, _, _ in mentions]
        quotes = [ReviewEvidenceQuote(review_id=rec.id, quote=_excerpt(rec.original_text)) for rec, _, _ in mentions[:3]]

        aspect_findings.append(
            AspectFindingResult(
                aspect_name=aspect,
                sentiment=asp_sentiment,
                mention_count=len(mentions),
                positive_mentions=p_m,
                negative_mentions=n_m,
                neutral_mentions=neu_m,
                confidence=None,  # Uncalibrated until human-evaluated
                supporting_review_ids=supporting_ids,
                evidence_quotes=quotes,
            )
        )

        if asp_sentiment == "positive":
            pro_label = f"{aspect} praised in {len(mentions)} review(s)."
            pros.append(pro_label)
            themes.append(
                ReviewThemeResult(
                    theme_type="pro",
                    label=pro_label,
                    mention_count=len(mentions),
                    supporting_review_ids=supporting_ids,
                    evidence_quotes=quotes,
                )
            )
        elif asp_sentiment == "negative":
            con_label = f"{aspect} flagged in {len(mentions)} review(s)."
            cons.append(con_label)
            themes.append(
                ReviewThemeResult(
                    theme_type="con",
                    label=con_label,
                    mention_count=len(mentions),
                    supporting_review_ids=supporting_ids,
                    evidence_quotes=quotes,
                )
            )

    recurring_concerns: List[str] = []
    for aspect, hits in concern_counter.most_common(6):
        if hits >= 1:
            neg_mentions = [
                rec
                for rec, lbl_s, sc in aspect_bucket[aspect]
                if lbl_s in ("negative", "mixed") or sc < -0.25
            ]
            severity = _compute_complaint_severity(
                neg_count=hits,
                total_reviews=count,
                negative_texts=[r.original_text for r in neg_mentions],
            )
            freq_ratio = round(hits / max(1, count), 2)
            lbl = f"{aspect} issues ({severity} severity) mentioned in {hits}/{count} review(s)."
            recurring_concerns.append(lbl)
            themes.append(
                ReviewThemeResult(
                    theme_type="recurring_complaint",
                    label=lbl,
                    mention_count=hits,
                    severity=severity,
                    frequency_ratio=freq_ratio,
                    supporting_review_ids=[r.id for r in neg_mentions],
                    evidence_quotes=[ReviewEvidenceQuote(review_id=r.id, quote=_excerpt(r.original_text)) for r in neg_mentions[:3]],
                )
            )

    evidence_conf, _conf_explanation = compute_evidence_confidence(
        review_count=count,
        aspects_covered=len(aspect_findings),
        total_category_aspects=len(aspect_keywords),
        source_type=source_type,
    )

    summary = (
        f"Analyzed {count} {source_label.lower()} review(s): "
        f"{pos_count} positive, {mixed_count} mixed, {neu_count} neutral, {neg_count} negative "
        f"(sentiment score: {sentiment_score:+.2f})."
    )
    limitations = (
        "Multilingual lexicon ABSA (English/Hindi/Hinglish) on user-provided/authorized text; "
        "confidence scores remain uncalibrated pending human evaluation."
    )

    insights = ReviewInsightsPayload(
        source_label=source_label,
        retrieved_at=datetime.now(timezone.utc),
        review_count=count,
        positive_count=pos_count,
        neutral_count=neu_count + mixed_count,
        negative_count=neg_count,
        sentiment_score=sentiment_score,
        summary=summary,
        pros=pros,
        cons=cons,
        recurring_concerns=recurring_concerns,
        aspects=aspects_summary,
        limitations=limitations,
    )

    analysis_run_id: Optional[str] = None
    if db is not None:
        analysis_run_id = str(uuid.uuid4())
        run = ReviewAnalysisRun(
            id=analysis_run_id,
            listing_id=listing_id,
            marketplace_code=marketplace_code if listing_id is not None else None,
            external_product_id=external_product_id,
            analysis_version=ANALYSIS_VERSION,
            model_name=MODEL_NAME,
            source_type=source_type,
            review_count=count,
            positive_count=pos_count,
            neutral_count=neu_count,
            negative_count=neg_count,
            mixed_count=mixed_count,
            average_rating=rating_dist.average_rating,
            rating_consistency=rating_dist.rating_consistency,
            overall_sentiment_score=sentiment_score,
            evidence_confidence=evidence_conf,
            confidence_calibrated=False,
            summary=summary,
            limitations=limitations,
        )
        db.add(run)
        db.flush()

        for af in aspect_findings:
            db.add(
                ReviewAspectFinding(
                    analysis_run_id=analysis_run_id,
                    aspect_name=af.aspect_name,
                    sentiment=af.sentiment,
                    mention_count=af.mention_count,
                    positive_mentions=af.positive_mentions,
                    negative_mentions=af.negative_mentions,
                    neutral_mentions=af.neutral_mentions,
                    confidence=af.confidence,
                    supporting_review_ids=af.supporting_review_ids,
                    evidence_quotes=[q.model_dump() for q in af.evidence_quotes],
                )
            )
        for th in themes:
            db.add(
                ReviewTheme(
                    analysis_run_id=analysis_run_id,
                    theme_type=th.theme_type,
                    label=th.label,
                    mention_count=th.mention_count,
                    supporting_review_ids=th.supporting_review_ids,
                    evidence_quotes=[q.model_dump() for q in th.evidence_quotes],
                )
            )
        db.commit()

    return analysis_run_id, insights, rating_dist, aspect_findings, themes


def analyze_user_reviews(
    *,
    reviews: Sequence[str] = (),
    raw_text: Optional[str] = None,
    source_label: str = "User provided",
) -> ReviewInsightsPayload:
    """Backward-compatible helper for stateless review analysis."""
    items = _split_reviews(reviews, raw_text)
    now_utc = datetime.now(timezone.utc)
    records = [
        IngestedReviewRecord(
            id=str(uuid.uuid4()),
            original_text=text,
            review_hash="",
            language="unknown",
            source_type="user_provided",
            source_label=source_label,
            ingested_at=now_utc,
        )
        for text in items
    ]
    _, insights, _, _, _ = analyze_ingested_reviews(records, source_label=source_label)
    return insights
