# BuySure Security & Data Policy

## 1. Credential Handling
- All API keys, OAuth client secrets, and affiliate tokens reside **exclusively on the backend** via environment variables.
- `.env` files are gitignored; `.env.example` documents required variables with empty placeholders.
- Frontend clients never receive or transmit third-party marketplace credentials.

## 2. URL Validation & SSRF Mitigation
- User-submitted product URLs must:
  - Use `https://` scheme only (length capped at 2048 chars).
  - Contain no embedded `username:password@` userinfo.
  - Contain no non-standard port.
  - Not resolve or point to private, loopback, link-local, or IP literal hosts.
  - Match an exact hostname in the registered marketplace's `allowed_domains` set (subdomains must be explicitly allowlisted; suffix tricks like `evil-flipkart.com` are rejected).
- The backend **never** sends HTTP requests to user-submitted URLs and sets `follow_redirects=False` on all outbound authorized API calls.

## 3. Data Provenance & Transparency
Every resolved product payload includes explicit provenance metadata:
- `data_source`: `live_api` | `cached` | `user_provided` | `unavailable`
- `connector_status`: `live` | `credentials_required` | `pending_access` | `disabled`
- `retrieved_at`: UTC ISO-8601 timestamp
- `cache_expires_at`: Optional UTC timestamp respecting provider caching/retention rules

## 4. Separation of Research & Live Production Data
- Academic/research datasets in `research/datasets/` are strictly isolated from live PostgreSQL marketplace tables.
- Model training and evaluation artifacts (`ml/evaluation/`) never write to production recommendation tables.

## 5. User-Provided Data & Prototype Testing Datasets
- Uploaded reviews or transcripts undergo strict content-type, size, and schema validation.
- BuySure never scrapes marketplace customer reviews and never labels `SIMULATED_TEST_REVIEWS` as genuine customer feedback.
- `SIMULATED_TEST_REVIEWS` (`backend/app/seed/simulated_reviews.json`) are deterministic prototype test datasets used only when explicitly requested via `/api/v1/catalog/{product_id}/intelligence` (`is_simulated=true`, `data_source_label="SIMULATED_TEST_REVIEWS"`). They omit fabricated ratings, dates, and verified-purchase flags.

## 6. Evidence Confidence Methodology
Evidence confidence (`0.00–1.00`, explicitly marked `confidence_calibrated=false` until human evaluation) is computed deterministically:
- `volume_factor = min(1.0, review_count / 20)`
- `aspect_coverage = min(1.0, aspects_covered / total_category_aspects)`
- `source_multiplier`: `1.0` (`authorized_api`/`licensed_dataset`), `0.75` (`user_provided`), `0.45` (`simulated_test_reviews`)
- `evidence_confidence = round(source_multiplier * (0.60 * volume_factor + 0.40 * aspect_coverage), 2)`

## 7. Product Quality Scoring & Safeguards (0–100)
- **Aspect Score**: `50.0 + 50.0 * ((positive - negative) / mention_count)`, clamped to `[0.0, 100.0]`. Aspects with zero mentions are marked `no_evidence` and excluded from the denominator.
- **Overall Quality Score**: `weighted_aspect_score - severity_penalty` (`critical: 6.0`, `high: 3.5`, `medium: 1.5`, `low: 0.5`, capped at `25.0`), returning `null` if `< 2` reviews or `< 2` covered aspects.
- **Safeguards**: Product quality (`0–100`) is strictly separated from `evidence_confidence` (`0–1`); small `SIMULATED_TEST_REVIEWS` samples (`< 10` reviews) never trigger a `BUY` recommendation; cross-category comparisons are rejected (`400 category_mismatch`).
