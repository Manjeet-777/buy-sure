"""YouTube Data API v3 product unboxing, review, and demonstration discovery service."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple
from urllib.parse import quote_plus

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.core.rate_limit import outbound_rate_limiter
from app.core.security import URLValidationError, create_safe_api_client, validate_api_base_url
from app.models.product import Product, YouTubeVideoCache
from app.schemas.youtube import ProductVideosResponse, YouTubeVideoItem

logger = get_logger("services.youtube_video_service")

SEARCH_VERSION = "yt-v1"
MAX_RETENTION_DAYS = 30

CATEGORY_DISCOVERY_MAP: Dict[str, List[str]] = {
    "mobile_phone": [
        "unboxing",
        "full_review",
        "camera_test",
        "battery_test",
        "gaming_performance",
        "long_term_review",
    ],
    "laptop": [
        "unboxing",
        "full_review",
        "gaming_performance",
        "benchmarks",
        "battery_test",
        "thermals_build",
    ],
    "tablet": [
        "unboxing",
        "display_review",
        "productivity",
        "gaming",
        "stylus_accessories",
    ],
    "mouse": [
        "unboxing",
        "gaming_performance",
        "ergonomics",
        "sensor_dpi_test",
        "long_term_usage",
    ],
    "monitor": [
        "unboxing",
        "display_colour",
        "gaming_performance",
        "refresh_rate_test",
        "productivity",
        "connectivity_ergonomics",
    ],
}

_DEFAULT_CATEGORIES = ["unboxing", "full_review", "performance_tests", "long_term_reviews"]

_VARIANT_TIER_TOKENS = frozenset(
    {
        "pro",
        "max",
        "plus",
        "ultra",
        "lite",
        "fe",
        "mini",
        "air",
        "se",
        "neo",
        "oled",
        "165hz",
        "144hz",
        "5g",
        "4g",
    }
)

_STORAGE_OR_RAM_RE = re.compile(r"\b(\d+(?:gb|tb))\b", re.IGNORECASE)
_ISO_DURATION_RE = re.compile(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")
_STOP_WORDS = frozenset({"with", "and", "for", "the", "inch", "edition", "series", "home", "wifi", "wi-fi"})


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def normalize_category_key(raw_category: Optional[str]) -> str:
    val = (raw_category or "").strip().lower()
    if val in ("mobile", "mobile_phone", "smartphone", "smartphones"):
        return "mobile_phone"
    if val in ("laptop", "laptops", "notebook"):
        return "laptop"
    if val in ("tablet", "tablets"):
        return "tablet"
    if val in ("mouse", "mice"):
        return "mouse"
    if val in ("monitor", "monitors"):
        return "monitor"
    return val or "general"


def get_categories_for_product(product: Product) -> List[str]:
    cat = normalize_category_key(product.category_path)
    cats = list(CATEGORY_DISCOVERY_MAP.get(cat, _DEFAULT_CATEGORIES))
    if cat == "tablet":
        specs = product.specifications if isinstance(product.specifications, dict) else {}
        editorial_text = str(product.editorial or "").lower()
        has_stylus = bool(specs.get("included_accessory")) or "pen" in editorial_text or "pencil" in editorial_text
        if not has_stylus and "stylus_accessories" in cats:
            cats.remove("stylus_accessories")
    return cats


def build_canonical_product_name(product: Product) -> str:
    brand = (product.brand or "").strip()
    model = (product.model or "").strip()
    title = (product.canonical_title or "").strip()
    if brand and model:
        if model.lower().startswith(brand.lower()):
            return model
        return f"{brand} {model}"
    if title:
        # Strip parenthetical/storage suffixes if present
        return re.sub(r"\s*\([^)]*\)\s*", " ", title).strip()
    return brand or model or product.id


def build_search_queries(product: Product) -> List[Tuple[str, str]]:
    """Build ordered canonical search queries (primary first, secondary fallback)."""
    base = build_canonical_product_name(product)
    cat = normalize_category_key(product.category_path)
    queries: List[Tuple[str, str]] = [
        ("unboxing", f"{base} unboxing review"),
        ("full_review", f"{base} full review"),
    ]
    if cat == "mobile_phone":
        queries.append(("camera_test", f"{base} camera battery test"))
        queries.append(("long_term_review", f"{base} long term review"))
    elif cat == "laptop":
        queries.append(("gaming_performance", f"{base} performance thermals test"))
        queries.append(("battery_test", f"{base} battery benchmarks review"))
    elif cat == "tablet":
        queries.append(("display_review", f"{base} display gaming review"))
    elif cat == "mouse":
        queries.append(("gaming_performance", f"{base} sensor ergonomics review"))
    elif cat == "monitor":
        queries.append(("display_colour", f"{base} display refresh rate test"))
    else:
        queries.append(("performance_tests", f"{base} performance test"))
    return queries


def build_fallback_youtube_search_url(product: Product) -> str:
    base = build_canonical_product_name(product)
    return f"https://www.youtube.com/results?search_query={quote_plus(f'{base} unboxing review')}"


def format_iso_duration(duration_iso: Optional[str]) -> Optional[str]:
    if not duration_iso or not isinstance(duration_iso, str):
        return None
    m = _ISO_DURATION_RE.match(duration_iso.strip())
    if not m:
        return None
    hours = int(m.group(1) or 0)
    minutes = int(m.group(2) or 0)
    seconds = int(m.group(3) or 0)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


def _tokenize_model(text: str) -> List[str]:
    return [t for t in re.split(r"[^a-z0-9]+", text.lower()) if t and t not in _STOP_WORDS]


def evaluate_video_relevance(
    product: Product,
    title: str,
    description: str = "",
) -> Tuple[bool, str, Optional[str]]:
    """
    Strictly verify that a YouTube video matches the exact canonical product.

    Returns (accepted, relevance_match, variant_note).
    """
    title_l = title.lower()
    combined_l = f"{title} {description}".lower()
    title_tokens = set(_tokenize_model(title))

    brand = (product.brand or "").strip().lower()
    model = (product.model or "").strip().lower()
    canonical_name = build_canonical_product_name(product)
    model_tokens = _tokenize_model(model or canonical_name)

    # Reject generic multi-product comparison videos when title compares two different devices
    if re.search(r"\bvs\.?\b", title_l):
        return False, "rejected", None

    # Brand check (allow Apple iPhone / iPad titles that omit 'Apple' if full model matches)
    if brand and brand not in combined_l and brand != "apple":
        return False, "rejected", None

    # All core model tokens must appear in the video title (not just description)
    # Ignore pure single-letter tokens unless paired
    significant_tokens = [t for t in model_tokens if len(t) >= 2 or t.isdigit()]
    if not significant_tokens:
        return False, "rejected", None

    # Require exact model phrase or all significant model tokens in the title
    if model and model not in title_l:
        missing = [t for t in significant_tokens if t not in title_tokens]
        if missing:
            return False, "rejected", None

    # Reject adjacent model-number mismatches (e.g., "iPhone 16" for "iPhone 17")
    # Check if the video title has a different standalone model number right after the series word
    for idx, tok in enumerate(model_tokens):
        if tok.isdigit() and idx > 0:
            prev_tok = model_tokens[idx - 1]
            pattern = re.compile(rf"\b{re.escape(prev_tok)}\s+(\d+)\b")
            for found_num in pattern.findall(title_l):
                if found_num != tok:
                    return False, "rejected", None

    # Reject tier-suffix mismatches (Pro, Pro Max, Plus, Ultra, Lite, FE, Mini, Air, SE, 165Hz, OLED)
    # when those suffixes are NOT part of the canonical product model/title.
    canonical_tier_tokens = set(_tokenize_model(f"{product.model or ''} {product.canonical_title or ''}"))
    for tier in _VARIANT_TIER_TOKENS:
        if tier in title_tokens and tier not in canonical_tier_tokens:
            return False, "rejected", None

    # Check if a different storage/RAM variant is mentioned in the title
    product_variant_str = f"{product.canonical_title or ''} {product.variant or ''}".lower()
    product_capacities = {m.lower() for m in _STORAGE_OR_RAM_RE.findall(product_variant_str)}
    title_capacities = {m.lower() for m in _STORAGE_OR_RAM_RE.findall(title_l)}
    if product_capacities and title_capacities and not (title_capacities & product_capacities):
        return (
            True,
            "related_variant",
            f"Covers a different storage/memory variant of {canonical_name}.",
        )

    return True, "exact_model", None


def classify_video_category(
    product: Product,
    title: str,
    description: str,
    fallback_category: str,
) -> str:
    """Assign video to the most appropriate category-aware bucket for this product."""
    allowed = get_categories_for_product(product)
    text = f"{title} {description}".lower()

    keyword_rules: List[Tuple[str, Tuple[str, ...]]] = [
        ("unboxing", ("unbox", "unboxing", "hands on", "first look", "first impression")),
        ("long_term_review", ("long term", "long-term", "after 30 days", "after 6 months", "months later")),
        ("long_term_usage", ("long term", "long-term", "months later", "after use")),
        ("camera_test", ("camera", "photo", "video test", "low light")),
        ("battery_test", ("battery", "charging", "drain test", "screen on time")),
        ("refresh_rate_test", ("165hz", "144hz", "refresh rate", "ufo test", "response time")),
        ("display_colour", ("colour", "color", "srgb", "hdr", "panel", "brightness")),
        ("display_review", ("display", "screen", "brightness", "speakers")),
        ("thermals_build", ("thermal", "heating", "temperature", "fan noise", "build quality")),
        ("benchmarks", ("benchmark", "cinebench", "geekbench", "3dmark")),
        ("sensor_dpi_test", ("sensor", "dpi", "polling rate", "latency", "click test")),
        ("ergonomics", ("ergonomic", "grip", "comfort", "weight", "shape")),
        ("stylus_accessories", ("stylus", "s pen", "apple pencil", "keyboard")),
        ("productivity", ("productivity", "office", "coding", "study", "notes")),
        ("connectivity_ergonomics", ("ports", "hdmi", "vga", "stand", "vesa", "ergonomic")),
        ("gaming_performance", ("gaming", "fps", "pubg", "bgmi", "valorant", "performance")),
        ("gaming", ("gaming", "fps", "bgmi", "genshin")),
        ("full_review", ("full review", "review", "verdict", "pros and cons")),
    ]
    for category_key, keywords in keyword_rules:
        if category_key in allowed and any(kw in text for kw in keywords):
            return category_key

    return fallback_category if fallback_category in allowed else allowed[0]


class YouTubeVideoService:
    """Discovers and caches relevant YouTube videos using the official YouTube Data API v3."""

    _memory_cache: Dict[str, Tuple[datetime, ProductVideosResponse]] = {}

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings

    @property
    def settings(self) -> Settings:
        return self._settings or get_settings()

    @classmethod
    def clear_memory_cache(cls) -> None:
        cls._memory_cache.clear()

    def _get_cached(self, product: Product, db: Optional[Session]) -> Optional[ProductVideosResponse]:
        ttl_seconds = self.settings.youtube_cache_ttl_seconds
        if ttl_seconds <= 0:
            return None

        now = _utcnow()
        max_age_cutoff = now - timedelta(days=MAX_RETENTION_DAYS)

        if db is not None:
            row = db.execute(
                select(YouTubeVideoCache).where(
                    YouTubeVideoCache.product_id == product.id,
                    YouTubeVideoCache.search_version == SEARCH_VERSION,
                )
            ).scalar_one_or_none()
            if row is not None:
                retrieved_at = row.retrieved_at if row.retrieved_at.tzinfo else row.retrieved_at.replace(tzinfo=timezone.utc)
                expires_at = row.expires_at if row.expires_at.tzinfo else row.expires_at.replace(tzinfo=timezone.utc)
                if expires_at > now and retrieved_at > max_age_cutoff and isinstance(row.payload_json, dict):
                    try:
                        cached = ProductVideosResponse.model_validate(row.payload_json)
                        cached.cached = True
                        return cached
                    except Exception:
                        pass
                # Expired or >30 days old: delete stale cached entry per YouTube retention policy
                db.delete(row)
                db.commit()
            return None

        mem_entry = self._memory_cache.get(f"{product.id}:{SEARCH_VERSION}")
        if mem_entry is not None:
            expires_at, cached = mem_entry
            if expires_at > now and cached.last_updated > max_age_cutoff:
                copy = cached.model_copy(deep=True)
                copy.cached = True
                return copy
            self._memory_cache.pop(f"{product.id}:{SEARCH_VERSION}", None)
        return None

    def _store_cache(self, product: Product, response: ProductVideosResponse, db: Optional[Session]) -> None:
        ttl_seconds = min(self.settings.youtube_cache_ttl_seconds, MAX_RETENTION_DAYS * 86_400)
        if ttl_seconds <= 0 or response.status not in ("success", "partial", "no_results"):
            return

        now = _utcnow()
        expires_at = now + timedelta(seconds=ttl_seconds)
        payload = response.model_dump(mode="json")

        if db is not None:
            row = db.execute(
                select(YouTubeVideoCache).where(
                    YouTubeVideoCache.product_id == product.id,
                    YouTubeVideoCache.search_version == SEARCH_VERSION,
                )
            ).scalar_one_or_none()
            if row is None:
                row = YouTubeVideoCache(
                    id=str(uuid.uuid4()),
                    product_id=product.id,
                    search_version=SEARCH_VERSION,
                    payload_json=payload,
                    retrieved_at=now,
                    expires_at=expires_at,
                )
                db.add(row)
            else:
                row.payload_json = payload
                row.retrieved_at = now
                row.expires_at = expires_at
            db.commit()
        else:
            self._memory_cache[f"{product.id}:{SEARCH_VERSION}"] = (expires_at, response.model_copy(deep=True))

    async def get_product_videos(
        self,
        product: Product,
        db: Optional[Session] = None,
        client: Optional[httpx.AsyncClient] = None,
    ) -> ProductVideosResponse:
        categories = get_categories_for_product(product)
        empty_buckets: Dict[str, List[YouTubeVideoItem]] = {c: [] for c in categories}
        product_name = build_canonical_product_name(product)
        fallback_url = build_fallback_youtube_search_url(product)
        category_name = normalize_category_key(product.category_path)

        cached = self._get_cached(product, db)
        if cached is not None:
            return cached

        api_key = (self.settings.youtube_api_key or "").strip()
        if not api_key:
            return ProductVideosResponse(
                product_id=product.id,
                product_name=product_name,
                category=category_name,
                source="YouTube",
                status="missing_api_key",
                message="YouTube discovery setup required. Configure YOUTUBE_API_KEY on the backend.",
                cached=False,
                fallback_search_url=fallback_url,
                categories=categories,
                videos=empty_buckets,
                total_videos=0,
                last_updated=_utcnow(),
            )

        try:
            validated_base = validate_api_base_url(self.settings.youtube_api_base_url, self.settings.trusted_api_hosts)
            base_url = validated_base.normalized_url.rstrip("/")
        except URLValidationError:
            return ProductVideosResponse(
                product_id=product.id,
                product_name=product_name,
                category=category_name,
                source="YouTube",
                status="api_unavailable",
                message="Video discovery is temporarily unavailable due to API host configuration.",
                cached=False,
                fallback_search_url=fallback_url,
                categories=categories,
                videos=empty_buckets,
                total_videos=0,
                last_updated=_utcnow(),
            )

        if not outbound_rate_limiter.allow("youtube_api", self.settings.outbound_rate_limit_per_minute):
            return ProductVideosResponse(
                product_id=product.id,
                product_name=product_name,
                category=category_name,
                source="YouTube",
                status="quota_exceeded",
                message="YouTube API request rate limit reached. Please retry shortly.",
                cached=False,
                fallback_search_url=fallback_url,
                categories=categories,
                videos=empty_buckets,
                total_videos=0,
                last_updated=_utcnow(),
            )

        queries = build_search_queries(product)
        candidate_ids: List[str] = []
        candidate_hints: Dict[str, str] = {}
        seen_ids: set[str] = set()
        partial_error = False

        async def _execute_discovery(http_client: httpx.AsyncClient) -> Tuple[str, str]:
            nonlocal partial_error
            # Primary query first; run secondary queries only if exact-model candidates < 4
            for q_idx, (cat_hint, query_str) in enumerate(queries):
                if q_idx > 0 and len(candidate_ids) >= 4:
                    break
                if q_idx >= 2 and len(candidate_ids) >= 4:
                    break
                try:
                    search_resp = await http_client.get(
                        f"{base_url}/search",
                        params={
                            "part": "snippet",
                            "q": query_str,
                            "type": "video",
                            "regionCode": "IN",
                            "relevanceLanguage": "en",
                            "safeSearch": "moderate",
                            "videoEmbeddable": "true",
                            "maxResults": 10,
                            "key": api_key,
                        },
                    )
                except (httpx.TimeoutException, httpx.HTTPError):
                    if not candidate_ids:
                        return "api_unavailable", "Video discovery is temporarily unavailable."
                    partial_error = True
                    break

                if search_resp.status_code in (403, 429):
                    try:
                        err_json = search_resp.json()
                        reasons = [
                            e.get("reason", "")
                            for e in (err_json.get("error", {}).get("errors") or [])
                            if isinstance(e, dict)
                        ]
                        if any("quota" in r.lower() or "ratelimit" in r.lower() for r in reasons) or search_resp.status_code == 429:
                            return "quota_exceeded", "YouTube API daily quota exceeded. Please use the YouTube search link."
                    except ValueError:
                        pass
                    return "api_unavailable", "YouTube Data API rejected the request."

                if search_resp.status_code != 200:
                    if not candidate_ids:
                        return "api_unavailable", "Video discovery is temporarily unavailable."
                    partial_error = True
                    break

                payload = search_resp.json()
                for item in payload.get("items") or []:
                    if not isinstance(item, dict):
                        continue
                    vid = (item.get("id") or {}).get("videoId")
                    snippet = item.get("snippet") or {}
                    if not vid or vid in seen_ids:
                        continue
                    title = str(snippet.get("title") or "")
                    desc = str(snippet.get("description") or "")
                    accepted, _, _ = evaluate_video_relevance(product, title, desc)
                    if accepted:
                        seen_ids.add(vid)
                        candidate_ids.append(vid)
                        candidate_hints[vid] = cat_hint

            if not candidate_ids:
                return "no_results", f"No exact-product videos were found for {product_name}."

            # Single batched videos.list call for full metadata, duration, statistics & embeddable status
            try:
                videos_resp = await http_client.get(
                    f"{base_url}/videos",
                    params={
                        "part": "snippet,contentDetails,statistics,status",
                        "id": ",".join(candidate_ids[:20]),
                        "key": api_key,
                    },
                )
            except (httpx.TimeoutException, httpx.HTTPError):
                return "api_unavailable", "Video discovery is temporarily unavailable."

            if videos_resp.status_code in (403, 429):
                return "quota_exceeded", "YouTube API quota exceeded while retrieving video details."
            if videos_resp.status_code != 200:
                return "api_unavailable", "Video discovery is temporarily unavailable."

            now = _utcnow()
            v_payload = videos_resp.json()
            for v_item in v_payload.get("items") or []:
                if not isinstance(v_item, dict):
                    continue
                vid = v_item.get("id")
                snippet = v_item.get("snippet") or {}
                content_details = v_item.get("contentDetails") or {}
                statistics = v_item.get("statistics") or {}
                status_obj = v_item.get("status") or {}

                # Remove private, deleted, unembeddable, or IN-blocked videos
                if status_obj.get("privacyStatus") not in (None, "public"):
                    continue
                if status_obj.get("uploadStatus") in ("deleted", "rejected"):
                    continue
                if status_obj.get("embeddable") is False:
                    continue
                region_restriction = content_details.get("regionRestriction") or {}
                if "IN" in (region_restriction.get("blocked") or []):
                    continue

                title = str(snippet.get("title") or "").strip()
                desc = str(snippet.get("description") or "").strip()
                if not vid or not title:
                    continue

                accepted, rel_match, variant_note = evaluate_video_relevance(product, title, desc)
                if not accepted:
                    continue

                thumbs = snippet.get("thumbnails") or {}
                thumb_url = (
                    (thumbs.get("high") or {}).get("url")
                    or (thumbs.get("medium") or {}).get("url")
                    or (thumbs.get("default") or {}).get("url")
                )

                raw_views = statistics.get("viewCount")
                raw_likes = statistics.get("likeCount")
                view_count = int(raw_views) if raw_views is not None and str(raw_views).isdigit() else None
                like_count = int(raw_likes) if raw_likes is not None and str(raw_likes).isdigit() else None

                dur_iso = content_details.get("duration")
                cat_key = classify_video_category(
                    product,
                    title,
                    desc,
                    candidate_hints.get(vid, categories[0]),
                )

                empty_buckets.setdefault(cat_key, []).append(
                    YouTubeVideoItem(
                        video_id=vid,
                        title=title,
                        description=desc,
                        channel_title=str(snippet.get("channelTitle") or "YouTube Creator"),
                        channel_id=snippet.get("channelId"),
                        thumbnail_url=thumb_url,
                        published_at=snippet.get("publishedAt"),
                        duration=format_iso_duration(dur_iso),
                        duration_iso=dur_iso,
                        view_count=view_count,
                        like_count=like_count,
                        embeddable=status_obj.get("embeddable"),
                        video_url=f"https://www.youtube.com/watch?v={vid}",
                        search_category=cat_key,
                        relevance_match=rel_match,
                        variant_note=variant_note,
                        retrieved_at=now,
                    )
                )

            total = sum(len(items) for items in empty_buckets.values())
            if total == 0:
                return "no_results", f"No embeddable exact-product videos were found for {product_name}."
            if partial_error:
                return "partial", "Some video categories are unavailable right now."
            return "success", f"Found {total} relevant YouTube video(s) for {product_name}."

        if client is not None:
            result_status, result_message = await _execute_discovery(client)
        else:
            async with create_safe_api_client(
                trusted_hosts=self.settings.trusted_api_hosts,
                timeout_seconds=self.settings.request_timeout_seconds,
            ) as safe_client:
                result_status, result_message = await _execute_discovery(safe_client)

        total_videos = sum(len(items) for items in empty_buckets.values())
        logger.info(
            "YouTube video discovery completed",
            extra={
                "extra_fields": {
                    "product_id": product.id,
                    "status": result_status,
                    "total_videos": total_videos,
                }
            },
        )

        response = ProductVideosResponse(
            product_id=product.id,
            product_name=product_name,
            category=category_name,
            source="YouTube",
            status=result_status,
            message=result_message,
            cached=False,
            fallback_search_url=fallback_url,
            categories=categories,
            videos=empty_buckets,
            total_videos=total_videos,
            last_updated=_utcnow(),
        )
        self._store_cache(product, response, db)
        return response
