# BuySure

**BuySure** is an India-first, multi-marketplace AI-powered product intelligence platform built as a production-oriented modular monolith.

## Milestone 1 Scope

- Strict URL validation and SSRF protection across six Indian marketplaces:
  - **Flipkart** (`flipkart.com`) — Affiliate Product API integration, subject to access and permission.
  - **Amazon India** (`amazon.in`) — Prepared for Amazon Creators API (OAuth 2.0).
  - **Myntra** (`myntra.com`) — Connector skeleton (`pending_access`).
  - **Meesho** (`meesho.com`) — Connector skeleton (`pending_access`).
  - **Croma** (`croma.com`) — Connector skeleton (`pending_access`).
  - **Reliance Digital** (`reliancedigital.in`) — Connector skeleton (`pending_access`).
- FastAPI backend:
  - `GET /health`
  - `GET /api/v1/marketplaces`
  - `POST /api/v1/products/resolve`
- PostgreSQL-ready SQLAlchemy 2.0 models with data provenance and timestamps.
- Next.js, TypeScript and Tailwind CSS frontend.

> **Honesty guarantee:** BuySure does not scrape protected websites, invent endpoints, or return fake product, review, or recommendation data. Unconfigured or unapproved connectors report their actual availability status.

## Quick Start

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env
uvicorn app.main:app --reload --port 8000
```text
