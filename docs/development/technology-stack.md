# Prototype Technology Stack

- **Status:** Approved by the project owner on 2026-12-20 for W0.7 / Issue #59.
- **Scope:** Phase 0.5 prototype foundation; not a production deployment architecture.

## Selected stack

| Concern | Selection |
|---|---|
| Backend | Python 3.12+, FastAPI, Pydantic |
| Persistence foundation | SQLAlchemy 2, Alembic, PostgreSQL 17, psycopg 3 |
| Frontend | React (version pinned in package-lock.json), TypeScript, Vite |
| UI | Bootstrap 5.3, React-Bootstrap, Bootstrap Icons; SCSS theme |
| Backend tests and quality | pytest, FastAPI TestClient/HTTPX, Ruff |
| Frontend checks | TypeScript compiler and Vite production build |
| Local infrastructure | Docker Compose |
| CI | GitHub Actions |
| Python dependency management | uv |

## Alternatives and trade-offs

| Alternative | Advantages | Why not selected for this prototype |
|---|---|---|
| Python + React (selected) | FastAPI exposes OpenAPI directly; Python ecosystem suits document processing and LLM integration; React/TypeScript supports a focused analyst workspace; separate backend/frontend testing | Two language toolchains and generated API types add some setup, controlled by lockfiles and CI drift checks |
| TypeScript full stack (e.g. Node API + React) | One primary language across client/server; straightforward shared types | Less aligned with the Python-first document/AI processing ecosystem and would require additional choices for data/ML tooling |
| Django + React | Mature batteries-included backend, ORM and admin | More framework surface than needed for a small modular-monolith prototype; FastAPI provides a smaller API-first foundation |
| Python server-rendered UI | One language and simpler deployment shape | Less suitable for the interaction-heavy analyst/agent workspace and future artifact panels |

The selected option prioritizes a thin API boundary, explicit module ownership, testability and future AI/document work. The trade-off is two independently managed dependency graphs; committed `uv.lock` and `package-lock.json` plus CI drift checks make them reproducible.

## Architectural rules

- Implement a modular monolith. Logical modules own their contracts and may not depend on another module's internals.
- Python module boundaries are enforced by `backend/tests/test_architecture_boundaries.py`; `app.api` and `app.auth` must not import one another. Shared primitives live in `app.common`; cross-module wiring belongs in the composition root (`app.main`). Extend the boundary matrix as new modules are introduced.
- HTTP routes are transport adapters; use cases and domain rules belong in application/domain modules.
- PostgreSQL is the source of truth (ADR-0004). The initial foundation declares the persistence toolchain; schema and repositories are introduced with relevant work packages.
- Browser code never receives provider credentials.
- All model access goes through the central AI Gateway. The selected live prototype provider is OpenAI API, using its OpenAI-compatible interface; provider details remain behind AI-04.
- Prototype interactive use may make live OpenAI requests only with synthetic/test data. Automated tests use mocks/fakes and must never call an external model. A mock/offline mode remains available.
- Provider credentials are injected through local environment configuration and must never be committed.
- The initial API/AUTH adapter is local-test-only. Header-based analyst/project context is a test harness, not authentication or production identity. Access fails closed against configured local analyst/project identifiers.

## OpenAPI and typed frontend client

- FastAPI is the source of truth for the API schema. `scripts/export_openapi.py` deterministically exports it to `backend/openapi.json`.
- `openapi-typescript` generates `frontend/src/api/schema.d.ts`; `frontend/src/api/client.ts` uses those generated types for API responses.
- CI re-exports OpenAPI and regenerates TypeScript declarations, failing when committed artifacts are stale.
- Regenerate locally with `PYTHONPATH=backend uv run python scripts/export_openapi.py`, then `cd frontend && npm ci && npm run generate:api`.

## Local development

Backend:

```bash
uv sync --extra dev
uv run uvicorn app.main:app --app-dir backend --reload
uv run ruff check backend
uv run pytest
```

Frontend:

```bash
cd frontend
npm install
npm run dev
npm run typecheck
npm run build
```

Local PostgreSQL: `docker compose up -d postgres`. Copy `.env.example` to `.env` and adjust local-only values. Never commit secrets. The OpenAI key is introduced with AI Gateway implementation, not needed by this foundation.

## Initial API surface

- `GET /health`: process health.
- `GET /api/v1/projects/{project_id}/context`: resolves the configured local analyst/project fixture and denies missing, unknown or cross-project context.

This endpoint is a narrow foundation check, not the final product API contract.

## Explicit limitations

- No production authentication, OIDC integration, enterprise membership source or production audit sink.
- No AI Gateway implementation or live provider call in this work package; those belong to Issue #62. Provider selection and runtime policy are fixed.
- No document ingestion, agent workflow, full authorization administration, migrations or production deployment.
- Dependency lockfiles and local execution/CI validation remain required before Issue #59 can be considered complete.

## UI standard (owner approved 2026-12-24)

Use Bootstrap 5.3 and React-Bootstrap for the active v2 workspace. Prefer standard grid, navigation, buttons, forms, alerts and dialogs; centralize theme variables in SCSS. Use Bootstrap Icons where meaningful, with accessible names for icon-only controls. Keep custom CSS for conversation and domain-specific artifact layouts only. Pin compatible dependencies and commit npm-generated lockfile; no CDN. Preserve API contracts, analyst decisions, keyboard navigation, draft state and MOCK/LIVE boundaries. Legacy regression route may retain existing styles. Verify desktop and narrow viewport E2E; Bootstrap alone does not establish WCAG compliance.
