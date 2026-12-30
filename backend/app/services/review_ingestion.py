"""Validated review ingestion, preprocessing, language detection, and duplicate suppression."""

from __future__ import annotations

import csv
import hashlib
import io
import re
import uuid
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import List, Optional, Sequence, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product import ProductListing
from app.models.review import CustomerReview
from app.schemas.review import IngestedReviewRecord, ReviewIngestRequest, ReviewInputItem

_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_WHITESPACE_RE = re.compile(r"\s+")
_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_LATIN_RE = re.compile(r"[a-zA-Z]")

_HINGLISH_MARKERS = frozenset(
    {
        "achha", "accha", "badiya", "badhiya", "bekaar", "bekar", "bakwas", "kharab",
        "kharaab", "sahi", "mast", "paisa", "vasool", "nahi", "nhi", "hai", "hain",
        "bohot", "bahut", "lekin", "thik", "theek", "kaafi", "kafi", "bilkul",
        "samajh", "chalta", "chalega", "gaya", "karo", "mat", "dhoka", "nakli",
        "asli", "zabardast", "behtareen", "faltu", "mehnga", "sasta",
    }
)

MAX_CSV_ROWS = 250


def clean_review_text(raw: str) -> str:
    """Strip control characters and outer whitespace while preserving user wording."""
    return _CONTROL_CHAR_RE.sub("", raw).strip()


def compute_review_hash(text: str) -> str:
    """Deterministic SHA-256 hash over normalized text for duplicate detection."""
    normalized = _WHITESPACE_RE.sub(" ", text.strip().lower())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def detect_review_language(text: str) -> str:
    """
    Lightweight language detector for English ('en'), Hindi ('hi'), and Hinglish ('hinglish').
    """
    devanagari_chars = len(_DEVANAGARI_RE.findall(text))
    latin_chars = len(_LATIN_RE.findall(text))

    if devanagari_chars > 0:
        if latin_chars > devanagari_chars:
            return "hinglish"
        return "hi"

    tokens = set(re.findall(r"[a-zA-Z]+", text.lower()))
    hinglish_hits = len(tokens & _HINGLISH_MARKERS)
    if hinglish_hits >= 2 or (hinglish_hits == 1 and len(tokens) <= 8):
        return "hinglish"

    if latin_chars > 0:
        return "en"
    return "unknown"


def _parse_optional_bool(raw: Optional[str]) -> Optional[bool]:
    if raw is None or not raw.strip():
        return None
    lowered = raw.strip().lower()
    if lowered in ("true", "1", "yes", "y"):
        return True
    if lowered in ("false", "0", "no", "n"):
        return False
    raise ValueError(f"Invalid boolean value '{raw}' for verified_purchase.")


def _parse_optional_rating(raw: Optional[str]) -> Optional[Decimal]:
    if raw is None or not raw.strip():
        return None
    try:
        val = Decimal(raw.strip())
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Invalid rating value '{raw}'. Expected a number between 1 and 5.") from exc
    if not val.is_finite() or val < Decimal("1") or val > Decimal("5"):
        raise ValueError(f"Rating '{raw}' out of range. Expected 1 to 5.")
    return val.quantize(Decimal("0.01"))


def _parse_optional_date(raw: Optional[str]) -> Optional[datetime]:
    if raw is None or not raw.strip():
        return None
    candidate = raw.strip()
    if candidate.endswith("Z"):
        candidate = candidate[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError as exc:
        raise ValueError(f"Invalid ISO-8601 review_date '{raw}'.") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def parse_csv_reviews(csv_content: str) -> List[ReviewInputItem]:
    """Parse structured CSV review content strictly without fabricating missing metadata."""
    reader = csv.DictReader(io.StringIO(csv_content.strip()))
    if not reader.fieldnames:
        raise ValueError("CSV content is empty or missing a header row.")

    field_map = {name.strip().lower(): name for name in reader.fieldnames if name}
    text_col = field_map.get("text") or field_map.get("review") or field_map.get("review_text")
    if not text_col:
        raise ValueError("CSV must contain a 'text', 'review', or 'review_text' column.")

    items: List[ReviewInputItem] = []
    for idx, row in enumerate(reader, start=1):
        if idx > MAX_CSV_ROWS:
            raise ValueError(f"CSV exceeds maximum of {MAX_CSV_ROWS} review rows.")
        raw_text = clean_review_text(row.get(text_col) or "")
        if len(raw_text) < 3:
            continue

        rating_col = field_map.get("rating")
        date_col = field_map.get("review_date") or field_map.get("date")
        verified_col = field_map.get("verified_purchase") or field_map.get("verified")
        reviewer_col = field_map.get("reviewer_label") or field_map.get("author")

        items.append(
            ReviewInputItem(
                text=raw_text,
                rating=_parse_optional_rating(row.get(rating_col)) if rating_col else None,
                review_date=_parse_optional_date(row.get(date_col)) if date_col else None,
                verified_purchase=_parse_optional_bool(row.get(verified_col)) if verified_col else None,
                reviewer_label=clean_review_text(row.get(reviewer_col) or "")[:120] or None if reviewer_col else None,
            )
        )
    return items


def collect_review_items(request: ReviewIngestRequest) -> Tuple[List[ReviewInputItem], int]:
    """Collect and validate review items from structured JSON, raw_text, and/or CSV."""
    collected: List[ReviewInputItem] = list(request.reviews)
    skipped = 0

    if request.raw_text:
        for line in re.split(r"\r?\n+", request.raw_text):
            cleaned = clean_review_text(line)
            if len(cleaned) >= 3:
                collected.append(ReviewInputItem(text=cleaned))
            elif cleaned:
                skipped += 1

    if request.csv_content:
        collected.extend(parse_csv_reviews(request.csv_content))

    return collected, skipped


def ingest_reviews(
    request: ReviewIngestRequest,
    *,
    db: Optional[Session] = None,
) -> Tuple[List[IngestedReviewRecord], int, int, Optional[str]]:
    """
    Validate, preprocess, deduplicate, and optionally persist customer reviews.

    Returns `(ingested_records, duplicate_count, skipped_count, listing_id)`.
    """
    items, skipped_count = collect_review_items(request)
    if not items:
        return [], 0, skipped_count, None

    listing_id: Optional[str] = None
    existing_hashes: set[str] = set()

    if db is not None and request.marketplace_code and request.external_product_id:
        listing = db.execute(
            select(ProductListing).where(
                ProductListing.marketplace_code == request.marketplace_code,
                ProductListing.external_product_id == request.external_product_id,
            )
        ).scalar_one_or_none()
        if listing is not None:
            listing_id = listing.id
            existing_rows = db.execute(
                select(CustomerReview.review_hash).where(CustomerReview.listing_id == listing_id)
            ).scalars().all()
            existing_hashes = set(existing_rows)

    seen_in_batch: set[str] = set()
    duplicate_count = 0
    ingested_records: List[IngestedReviewRecord] = []
    now_utc = datetime.now(timezone.utc)

    for item in items:
        cleaned = clean_review_text(item.text)
        review_hash = compute_review_hash(cleaned)

        if review_hash in seen_in_batch or review_hash in existing_hashes:
            duplicate_count += 1
            continue
        seen_in_batch.add(review_hash)

        lang = detect_review_language(cleaned)
        review_id = str(uuid.uuid4())

        if db is not None:
            db.add(
                CustomerReview(
                    id=review_id,
                    listing_id=listing_id,
                    marketplace_code=request.marketplace_code if listing_id is not None else None,
                    external_product_id=request.external_product_id,
                    review_hash=review_hash,
                    original_text=cleaned,
                    language=lang,
                    rating=item.rating,
                    review_date=item.review_date,
                    verified_purchase=item.verified_purchase,
                    reviewer_label=item.reviewer_label,
                    source_type=request.source_type.value,
                    source_label=request.source_label,
                    provenance_notes=request.provenance_notes,
                    ingested_at=now_utc,
                )
            )

        ingested_records.append(
            IngestedReviewRecord(
                id=review_id,
                original_text=cleaned,
                review_hash=review_hash,
                language=lang,
                rating=item.rating,
                review_date=item.review_date,
                verified_purchase=item.verified_purchase,
                reviewer_label=item.reviewer_label,
                source_type=request.source_type.value,
                source_label=request.source_label,
                ingested_at=now_utc,
            )
        )

    if db is not None and ingested_records:
        db.commit()

    return ingested_records, duplicate_count, skipped_count, listing_id
