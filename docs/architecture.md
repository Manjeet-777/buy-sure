# BuySure Architecture

BuySure is an India-first, multi-marketplace product intelligence platform structured as a **modular monolith**. It prioritizes legal, authorized API integrations, strict SSRF/URL security, data provenance tracking, and explainable recommendations.

## System Topology (Milestone 1)

```
+-------------------------------------------------------------------+
|                        Next.js Frontend                           |
|   App Router · TypeScript · Tailwind CSS · shadcn/ui components   |
+---------------------------------+---------------------------------+
                                  | REST (JSON over HTTPS/HTTP)
                                  v
+-------------------------------------------------------------------+
|                      FastAPI Modular Monolith                     |
|                                                                   |
|  API Layer (/health, /api/v1/marketplaces, /api/v1/products/...)  |
|       |                                                           |
|       v                                                           |
|  Security & URL Validator (Allowlists, SSRF guard, ID parsing)    |
|       |                                                           |
|       v                                                           |
|  Product Resolver Service                                         |
|       |                                                           |
|       +---> Connector Registry ---> Independent Connectors:       |
|       |       - Flipkart (Affiliate API v1.0, live when keyed)    |
|       |       - Amazon India (Creators API OAuth 2.0 prep)        |
|       |       - Myntra / Meesho / Croma / Reliance (Pending)      |
|       |                                                           |
|       +---> Future Subsystems (Disabled in Milestone 1):          |
|               - Pricing Intelligence (BuyHatke abstraction)       |
|               - YouTube Data API v3 & Authorized Transcripts      |
|               - Review & ML/RAG Engine (ml/ & pgvector)           |
+---------------------------------+---------------------------------+
                                  | SQLAlchemy 2.0
                                  v
+-------------------------------------------------------------------+
|                  PostgreSQL (+ pgvector later)                    |
|  marketplaces · products · product_listings · price_snapshots     |
|  resolution_logs (with explicit provenance & timestamps)          |
+-------------------------------------------------------------------+
```

## Core Architectural Principles

1. **Zero Arbitrary URL Fetching (SSRF Prevention)**
   User-submitted URLs are parsed locally using `urllib.parse`, validated against strict scheme (`https`), port, IP-literal, userinfo, and per-marketplace domain allowlists, and mapped to a canonical product identifier (`pid`, `ASIN`, etc.). The backend **never** performs outbound HTTP requests to user-provided URLs or follows arbitrary redirects.
2. **Independent Marketplace Connectors**
   Each marketplace implements `MarketplaceConnector` (`backend/app/connectors/base.py`). Adding an international marketplace later requires only registering a new connector with its `country_code`, `currency`, `allowed_domains`, and API client—no changes to core resolution orchestration.
3. **Honest Availability & Provenance**
   Every response attaches `provenance` (`data_source`: `live_api`, `cached`, `user_provided`, `unavailable`; `retrieved_at`; `connector_status`). When credentials or partner approvals are absent, the platform reports `credentials_required` or `pending_access` transparently rather than fabricating data.
4. **Strict Research vs. Production Separation**
   `ml/` and `research/` are isolated from `backend/app/`. Offline datasets (`research/datasets/`) are never mixed with live marketplace records in PostgreSQL.
