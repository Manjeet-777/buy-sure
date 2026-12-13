# CLAUDE.md — BuySure Project Context

See [AGENTS.md](AGENTS.md) and [docs/architecture.md](docs/architecture.md).

## Key Commands
- Backend dev server: `cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000`
- Backend tests: `cd backend && .venv/bin/pytest -v`
- Frontend dev server: `cd frontend && npm run dev`
- Frontend tests: `cd frontend && npm test`

## Architecture Summary
- `backend/`: FastAPI + Pydantic v2 + SQLAlchemy 2.0 + HTTPX
- `frontend/`: Next.js App Router + TypeScript + Tailwind CSS
- `ml/`: Future sentiment, aspect extraction, embeddings, evaluation (offline/decoupled)
- `research/`: Datasets, experiments, paper drafts (strictly isolated from live DB)
- `docs/`: Architecture, API access matrix, security/data policy
