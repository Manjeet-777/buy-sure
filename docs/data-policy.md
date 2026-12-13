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

## 5. User-Provided Data (Future Milestones)
- Uploaded reviews or transcripts must undergo strict file/content-type validation, size limits, and user-initiated deletion support.
- BuySure never generates synthetic or fake customer reviews.
