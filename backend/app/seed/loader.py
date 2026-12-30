"""Idempotent, repeatable database seeder for the BuySure curated product catalogue."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models.base import SessionLocal, init_db
from app.models.catalog import CuratedProduct, CuratedVideoReference

DEFAULT_SEED_PATH = Path(__file__).resolve().parent / "curated_catalog.json"
DEFAULT_SIMULATED_REVIEWS_PATH = Path(__file__).resolve().parent / "simulated_reviews.json"


def load_simulated_reviews_for_product(
    product_id: str,
    reviews_path: Path = DEFAULT_SIMULATED_REVIEWS_PATH,
) -> List[Dict[str, Any]]:
    """Return clearly labelled SIMULATED_TEST_REVIEWS entries for a specific curated product."""
    if not reviews_path.exists():
        return []
    with reviews_path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        return []
    items = data.get(product_id, [])
    return list(items) if isinstance(items, list) else []


def _parse_dt(raw: str) -> datetime:
    candidate = raw.strip()
    if candidate.endswith("Z"):
        candidate = candidate[:-1] + "+00:00"
    dt = datetime.fromisoformat(candidate)
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def load_seed_entries(seed_path: Path = DEFAULT_SEED_PATH) -> List[Dict[str, Any]]:
    with seed_path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, list):
        raise ValueError("Curated catalogue seed file must be a JSON array.")
    return data


def seed_curated_catalog(db: Session, seed_path: Path = DEFAULT_SEED_PATH) -> int:
    """Upsert curated products and verified video references idempotently."""
    entries = load_seed_entries(seed_path)
    upserted = 0

    for entry in entries:
        prod_id = entry["id"]
        existing = db.get(CuratedProduct, prod_id)
        last_verified = _parse_dt(entry["last_verified_at"])

        if existing is None:
            existing = CuratedProduct(
                id=prod_id,
                brand=entry["brand"],
                model=entry["model"],
                variant=entry["variant"],
                category=entry["category"],
                subcategory=entry["subcategory"],
                manufacturer_url=entry["manufacturer_url"],
                flipkart_pid=entry.get("flipkart_pid"),
                flipkart_url=entry.get("flipkart_url"),
                amazon_asin=entry.get("amazon_asin"),
                amazon_url=entry.get("amazon_url"),
                specifications=entry.get("specifications", {}),
                source_urls=entry.get("source_urls", []),
                image_references=entry.get("image_references", []),
                alternative_product_ids=entry.get("alternative_product_ids", []),
                provenance_label=entry.get("provenance_label", "VERIFIED_PRODUCT_INFORMATION"),
                verification_status=entry.get("verification_status", "manufacturer_verified"),
                last_verified_at=last_verified,
            )
            db.add(existing)
        else:
            existing.brand = entry["brand"]
            existing.model = entry["model"]
            existing.variant = entry["variant"]
            existing.category = entry["category"]
            existing.subcategory = entry["subcategory"]
            existing.manufacturer_url = entry["manufacturer_url"]
            existing.flipkart_pid = entry.get("flipkart_pid")
            existing.flipkart_url = entry.get("flipkart_url")
            existing.amazon_asin = entry.get("amazon_asin")
            existing.amazon_url = entry.get("amazon_url")
            existing.specifications = entry.get("specifications", {})
            existing.source_urls = entry.get("source_urls", [])
            existing.image_references = entry.get("image_references", [])
            existing.alternative_product_ids = entry.get("alternative_product_ids", [])
            existing.provenance_label = entry.get("provenance_label", "VERIFIED_PRODUCT_INFORMATION")
            existing.verification_status = entry.get("verification_status", "manufacturer_verified")
            existing.last_verified_at = last_verified

        db.flush()

        # Sync verified video references cleanly without fabricating any
        existing.video_references.clear()
        for vid in entry.get("video_references", []):
            existing.video_references.append(
                CuratedVideoReference(
                    curated_product_id=prod_id,
                    video_id=vid["video_id"],
                    title=vid["title"],
                    channel=vid["channel"],
                    url=vid["url"],
                    video_category=vid["video_category"],
                    verified_at=_parse_dt(vid["verified_at"]),
                )
            )
        upserted += 1

    db.commit()
    return upserted


if __name__ == "__main__":
    init_db()
    with SessionLocal() as session:
        count = seed_curated_catalog(session)
    print(f"Seeded {count} curated products.")
    sys.exit(0)
