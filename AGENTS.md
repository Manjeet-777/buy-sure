# AGENTS.md — BuySure Engineering Guidelines

## Non-Negotiable Rules
1. **No Fake Data**: Never fabricate product metadata, prices, reviews, transcripts, or ML metrics.
2. **No Unauthorized Scraping**: Never fetch or parse protected storefront HTML. Only call authorized APIs with valid credentials.
3. **Strict SSRF Protection**: Never send HTTP requests to user-submitted URLs. Always validate URLs against strict per-marketplace domain allowlists and extract IDs locally.
4. **Backend-Only Secrets**: Keep all API keys and affiliate tokens in backend environment variables (`.env`), never in `frontend/`.
5. **Modular Monolith**: Keep marketplace connectors independent under `backend/app/connectors/marketplaces/`. Keep `ml/` and `research/` strictly separated from live production tables.
6. **Milestone Discipline**: Complete and verify each milestone with automated tests before advancing.
