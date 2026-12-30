"""Idempotent importer for BuySure seed_data.json (25 products, 50 listings, 15+75 reviews, 25 demo histories)."""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import parse_qs, urlsplit

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.connectors.registry import MarketplaceRegistry
from app.core.config import get_settings
from app.models.base import SessionLocal, init_db
from app.models.marketplace import MarketplaceRecord
from app.models.product import PriceSnapshot, Product, ProductListing
from app.models.review import CustomerReview
from app.services.review_ingestion import compute_review_hash, detect_review_language

DEFAULT_SEED_V2_PATH = Path(__file__).resolve().parents[2] / "data" / "buysure_seed_v2" / "seed_data.json"
_ITM_RE = re.compile(r"/p/(itm[a-zA-Z0-9]+)", re.IGNORECASE)
_ASIN_RE = re.compile(r"/(?:dp|gp/product)/([A-Z0-9]{10})(?:[/?]|$)", re.IGNORECASE)


def _parse_dt(raw: Optional[str]) -> Optional[datetime]:
    if not raw or not isinstance(raw, str):
        return None
    val = raw.strip()
    if not val:
        return None
    if len(val) == 10 and val[4] == "-" and val[7] == "-":
        return datetime.fromisoformat(f"{val}T00:00:00+00:00")
    if val.endswith("Z"):
        val = val[:-1] + "+00:00"
    dt = datetime.fromisoformat(val)
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _to_dec(value: Any) -> Optional[Decimal]:
    if value is None or isinstance(value, bool) or value == "":
        return None
    try:
        d = Decimal(str(value))
        return d if d.is_finite() else None
    except (InvalidOperation, ValueError):
        return None


def _extract_listing_external_id(entry: Dict[str, Any]) -> str:
    url = entry.get("product_url")
    marketplace = entry.get("marketplace")
    if isinstance(url, str) and url.strip():
        parsed = urlsplit(url.strip())
        if marketplace == "flipkart":
            pids = parse_qs(parsed.query).get("pid")
            if pids and pids[0].strip():
                return pids[0].strip().upper()
            m = _ITM_RE.search(parsed.path)
            if m:
                return m.group(1).lower()
        elif marketplace == "amazon_in":
            m = _ASIN_RE.search(parsed.path)
            if m:
                return m.group(1).upper()
    return str(entry["id"])


def _ensure_marketplaces(db: Session) -> None:
    registry = MarketplaceRegistry(settings=get_settings())
    for connector in registry.list_connectors():
        if db.get(MarketplaceRecord, connector.code) is None:
            db.add(
                MarketplaceRecord(
                    code=connector.code,
                    name=connector.name,
                    country_code=connector.country_code,
                    currency=connector.currency,
                    connector_status=connector.get_status().value,
                    allowed_domains=list(connector.allowed_domains),
                )
            )
    db.flush()


def import_seed_v2(db: Session, seed_path: Path = DEFAULT_SEED_V2_PATH) -> Dict[str, int]:
    """Idempotently import buysure_best_seed_v2/seed_data.json inside a single transaction."""
    with seed_path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)

    sources_by_id: Dict[str, Dict[str, Any]] = {
        s["id"]: s for s in data.get("sources", []) if isinstance(s, dict) and s.get("id")
    }
    now_utc = datetime.now(timezone.utc)
    counts = {"products": 0, "listings": 0, "reviews": 0, "demo_reviews": 0, "demo_price_points": 0}

    try:
        _ensure_marketplaces(db)

        # 1. Upsert canonical products
        for p in data.get("products", []):
            prod_id = p["id"]
            src_records = [sources_by_id[sid] for sid in p.get("source_ids", []) if sid in sources_by_id]
            meta_json = {
                "selection_note": p.get("selection_note"),
                "model_identity": p.get("model_identity"),
                "availability_of_data": p.get("availability_of_data"),
                "price_segment_snapshot": p.get("price_segment_snapshot"),
            }
            existing = db.get(Product, prod_id)
            if existing is None:
                existing = Product(
                    id=prod_id,
                    canonical_title=p.get("name"),
                    brand=p.get("brand"),
                    model=p.get("model"),
                    variant=p.get("variant"),
                    category_path=p.get("category"),
                    description=p.get("description"),
                    description_type=p.get("description_type"),
                    specifications=p.get("specifications") or {},
                    editorial=p.get("editorial") or {},
                    image_info=p.get("image") or {},
                    source_urls=p.get("source_urls") or [],
                    source_records=src_records,
                    metadata_json=meta_json,
                    is_seed_data=True,
                )
                db.add(existing)
            else:
                existing.canonical_title = p.get("name")
                existing.brand = p.get("brand")
                existing.model = p.get("model")
                existing.variant = p.get("variant")
                existing.category_path = p.get("category")
                existing.description = p.get("description")
                existing.description_type = p.get("description_type")
                existing.specifications = p.get("specifications") or {}
                existing.editorial = p.get("editorial") or {}
                existing.image_info = p.get("image") or {}
                existing.source_urls = p.get("source_urls") or []
                existing.source_records = src_records
                existing.metadata_json = meta_json
                existing.is_seed_data = True
            counts["products"] += 1
        db.flush()

        # 2. Upsert marketplace listings
        listing_id_by_prod_mp: Dict[tuple[str, str], str] = {}
        for l_entry in data.get("marketplace_listings", []):
            lid = l_entry["id"]
            mp_code = l_entry["marketplace"]
            ext_id = _extract_listing_external_id(l_entry)
            checked_at = _parse_dt(l_entry.get("checked_at")) or now_utc
            avail_status = l_entry.get("availability_status")
            in_stock = True if avail_status == "in_stock" else (False if avail_status == "out_of_stock" else None)
            prod_obj = db.get(Product, l_entry["product_id"])

            existing_l = db.get(ProductListing, lid)
            if existing_l is None:
                existing_l = db.execute(
                    select(ProductListing).where(
                        ProductListing.marketplace_code == mp_code,
                        ProductListing.external_product_id == ext_id,
                    )
                ).scalar_one_or_none()

            raw_meta = {
                "note": l_entry.get("note"),
                "listing_url_status": l_entry.get("listing_url_status"),
                "price_status": l_entry.get("price_status"),
                "rating_status": l_entry.get("rating_status"),
                "rating_count_semantics": l_entry.get("rating_count_semantics"),
                "written_review_count_semantics": l_entry.get("written_review_count_semantics"),
                "seller_status": l_entry.get("seller_status"),
                "availability_note": l_entry.get("availability_note"),
                "access_note": l_entry.get("access_note"),
                "search_query": l_entry.get("search_query"),
            }

            if existing_l is None:
                existing_l = ProductListing(
                    id=lid,
                    product_id=l_entry["product_id"],
                    marketplace_code=mp_code,
                    external_product_id=ext_id,
                    canonical_url=l_entry.get("product_url"),
                    title=prod_obj.canonical_title if prod_obj else None,
                    brand=prod_obj.brand if prod_obj else None,
                    description=prod_obj.description if prod_obj else None,
                    currency=l_entry.get("currency") or "INR",
                    current_price=_to_dec(l_entry.get("current_price")),
                    mrp=_to_dec(l_entry.get("mrp")),
                    discount_percent=l_entry.get("discount_percent"),
                    rating=_to_dec(l_entry.get("rating")),
                    rating_count=l_entry.get("rating_count"),
                    written_review_count=l_entry.get("written_review_count"),
                    in_stock=in_stock,
                    availability_status=avail_status,
                    seller_name=l_entry.get("seller_name"),
                    listing_kind=l_entry.get("listing_kind"),
                    data_status=l_entry.get("data_status"),
                    search_url=l_entry.get("search_url"),
                    is_seed_data=True,
                    checked_at=checked_at,
                    data_source="cached",
                    connector_status="disabled",
                    raw_metadata=raw_meta,
                    retrieved_at=checked_at,
                )
                db.add(existing_l)
            else:
                existing_l.product_id = l_entry["product_id"]
                existing_l.external_product_id = ext_id
                existing_l.canonical_url = l_entry.get("product_url")
                existing_l.title = prod_obj.canonical_title if prod_obj else existing_l.title
                existing_l.brand = prod_obj.brand if prod_obj else existing_l.brand
                existing_l.description = prod_obj.description if prod_obj else existing_l.description
                existing_l.currency = l_entry.get("currency") or "INR"
                existing_l.current_price = _to_dec(l_entry.get("current_price"))
                existing_l.mrp = _to_dec(l_entry.get("mrp"))
                existing_l.discount_percent = l_entry.get("discount_percent")
                existing_l.rating = _to_dec(l_entry.get("rating"))
                existing_l.rating_count = l_entry.get("rating_count")
                existing_l.written_review_count = l_entry.get("written_review_count")
                existing_l.in_stock = in_stock
                existing_l.availability_status = avail_status
                existing_l.seller_name = l_entry.get("seller_name")
                existing_l.listing_kind = l_entry.get("listing_kind")
                existing_l.data_status = l_entry.get("data_status")
                existing_l.search_url = l_entry.get("search_url")
                existing_l.is_seed_data = True
                existing_l.checked_at = checked_at
                existing_l.raw_metadata = raw_meta
                existing_l.retrieved_at = checked_at
            listing_id_by_prod_mp[(l_entry["product_id"], mp_code)] = existing_l.id
            counts["listings"] += 1
        db.flush()

        # 3. Upsert sourced paraphrased reviews + synthetic demo reviews
        for r_entry, is_synth in (
            *((r, False) for r in data.get("reviews", [])),
            *((r, True) for r in data.get("demo_reviews", [])),
        ):
            rid = r_entry["id"]
            text = (r_entry.get("review_summary") or r_entry.get("review_text") or "").strip()
            if not text:
                continue
            mp_code = r_entry.get("marketplace")
            lid = listing_id_by_prod_mp.get((r_entry["product_id"], mp_code)) if mp_code else None
            r_hash = compute_review_hash(text)
            lang = detect_review_language(text)
            src_type = "simulated_test_reviews" if is_synth else "licensed_dataset"
            src_label = r_entry.get("display_label") or ("DEMO — synthetic review example" if is_synth else "Customer review summary")

            existing_r = db.get(CustomerReview, rid)
            if existing_r is None:
                existing_r = CustomerReview(
                    id=rid,
                    product_id=r_entry["product_id"],
                    listing_id=lid,
                    marketplace_code=mp_code,
                    review_hash=r_hash,
                    review_title=r_entry.get("review_title"),
                    original_text=text,
                    language=lang,
                    rating=_to_dec(r_entry.get("review_rating")),
                    review_date=_parse_dt(r_entry.get("review_date")),
                    review_date_label=r_entry.get("review_date_label"),
                    verified_purchase=r_entry.get("verified_purchase"),
                    reviewer_label=r_entry.get("reviewer_identity"),
                    sentiment=r_entry.get("sentiment"),
                    is_synthetic=is_synth,
                    review_record_type=r_entry.get("review_record_type"),
                    display_label=src_label,
                    quoted_verbatim=r_entry.get("quoted_verbatim"),
                    source_url=r_entry.get("source_url"),
                    topic_tags=r_entry.get("topic_tags") or [],
                    source_type=src_type,
                    source_label=src_label,
                    provenance_notes=r_entry.get("content_note"),
                )
                db.add(existing_r)
            else:
                existing_r.product_id = r_entry["product_id"]
                existing_r.listing_id = lid
                existing_r.marketplace_code = mp_code
                existing_r.review_title = r_entry.get("review_title")
                existing_r.original_text = text
                existing_r.rating = _to_dec(r_entry.get("review_rating"))
                existing_r.review_date_label = r_entry.get("review_date_label")
                existing_r.verified_purchase = r_entry.get("verified_purchase")
                existing_r.sentiment = r_entry.get("sentiment")
                existing_r.is_synthetic = is_synth
                existing_r.review_record_type = r_entry.get("review_record_type")
                existing_r.display_label = src_label
                existing_r.quoted_verbatim = r_entry.get("quoted_verbatim")
                existing_r.source_url = r_entry.get("source_url")
                existing_r.topic_tags = r_entry.get("topic_tags") or []
                existing_r.provenance_notes = r_entry.get("content_note")
            counts["demo_reviews" if is_synth else "reviews"] += 1

        # 4. Upsert synthetic demo price history points
        for hist in data.get("demo_price_history", []):
            hid = hist["id"]
            pid = hist["product_id"]
            mp_code = hist.get("marketplace") or "flipkart"
            lid = listing_id_by_prod_mp.get((pid, mp_code))
            if not lid:
                continue
            for idx, pt in enumerate(hist.get("points", [])):
                snap_id = f"{hid}-{idx:02d}"
                obs_dt = _parse_dt(pt.get("date")) or now_utc
                price_val = _to_dec(pt.get("price_inr"))
                existing_s = db.get(PriceSnapshot, snap_id)
                if existing_s is None:
                    db.add(
                        PriceSnapshot(
                            id=snap_id,
                            listing_id=lid,
                            product_id=pid,
                            currency=hist.get("currency") or "INR",
                            selling_price=price_val,
                            data_source="simulated_test",
                            is_synthetic=True,
                            history_type=hist.get("history_type"),
                            display_label=hist.get("display_label"),
                            warning=hist.get("warning"),
                            observed_at=obs_dt,
                        )
                    )
                else:
                    existing_s.selling_price = price_val
                    existing_s.observed_at = obs_dt
                    existing_s.is_synthetic = True
                    existing_s.history_type = hist.get("history_type")
                    existing_s.display_label = hist.get("display_label")
                    existing_s.warning = hist.get("warning")
                counts["demo_price_points"] += 1

        db.commit()
        return counts
    except Exception:
        db.rollback()
        raise


if __name__ == "__main__":
    init_db()
    with SessionLocal() as session:
        summary = import_seed_v2(session)
    print(f"Imported seed_v2: {json.dumps(summary)}")
    sys.exit(0)
