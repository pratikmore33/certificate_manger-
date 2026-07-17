# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Stack

- **Backend:** FastAPI + SQLAlchemy + SQLite (`backend/`)
- **Frontend:** React 18 + Vite (`frontend/`)
- No auth, no migrations, no external state library, no linter or CI (yet).

## Running the app

```bash
# Backend (http://localhost:8000, docs at /docs)
cd backend && source .venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Frontend (http://localhost:5173)
cd frontend && npm run dev
```

New backend packages go in `backend/requirements.txt` with a `>=` floor. Frontend backend URL comes from `VITE_API_BASE_URL` in `frontend/.env` (default `http://localhost:8000`).

## Database lifecycle

There are **no migrations**. On startup the `lifespan` handler calls `Base.metadata.create_all` (creates missing tables only). **Editing a model does not update `backend/app.db`** — you must delete it and restart:

```bash
rm backend/app.db   # uvicorn restart recreates + reseeds tables
```

Always tell the user to do this whenever a model changes.

## Backend layer order (build bottom-up)

```
models.py    ORM columns — Mapped[...] / mapped_column(...)
schemas.py   Pydantic — …Base / …Create / …Update (all optional) / …Response
crud.py      DB helpers — thin, no HTTPException, no status codes
main.py      Routes — own all HTTP: status codes, 404/409 checks, response_model=
database.py  engine + Base + get_db (rarely changes)
config.py    Settings via pydantic-settings (.env overrides)
```

Key rules:
- **CRUD stays thin.** Fetch the record in the route, raise `404` if missing, then pass the ORM object to the CRUD mutator — don't re-query in CRUD.
- **Partial updates.** `…Update` has every field optional; `update_*` does `model_dump(exclude_unset=True)` + `setattr` only the supplied fields.
- **409 before DB constraint.** Query for collision before create/key-change; raise `HTTPException(409, "plain user-facing message")`.
- **Status codes:** `201` create · `204` delete (`Response(status_code=204)`, no body) · `404` missing · `409` conflict · `422` validation (automatic).

## Frontend layer order

```
src/api/client.js     fetchJSON helper + one named export per endpoint
src/App.jsx           useApi (reads) + section components (mutations)
src/components/       presentational — data + callbacks via props, no fetching
```

Key rules:
- **Never call `fetch` directly in components** — always go through `client.js`.
- **After any successful mutation call `refresh()`** — don't splice local state.
- **Display order:** `loading → error → empty → content`.
- **`fetchJSON` handles all error parsing** — just `catch (err)` and show `err.message` in the UI; don't re-parse responses or branch on status codes.
- Plain CSS in `src/index.css`; reuse existing classes (`card`, `btn-primary`, `btn-ghost`, `state`, `alert alert-error`, `empty-state`). No inline styles, no CSS framework.

## Testing

No suite is configured yet. When adding the first tests:

**Backend (pytest + TestClient):**
```bash
cd backend && source .venv/bin/activate
pip install pytest httpx
pytest                                  # all tests
pytest backend/tests/test_foo.py::test_name   # single test
```
Use a separate disposable SQLite DB per run — never `app.db`. Override `get_db` to inject a test session. Tests live in `backend/tests/`.

**Frontend (Vitest + React Testing Library):**
```bash
cd frontend
npm install -D vitest @testing-library/react @testing-library/jest-dom @testing-library/user-event jsdom
npm test                                # all tests
npx vitest run src/components/Foo.test.jsx   # single file
```
Mock `src/api/client.js` exports rather than the network. Set `test.environment: 'jsdom'` in `vite.config.js`.

## Workflow for new features

This repo is **spec-first**. Use the `fullstack-app-workflow` skill for any feature request that isn't already a single well-scoped edit. The pipeline:

1. **Interview** — resolve entity fields, uniqueness, CRUD operations, validation, lifecycle, scale.
2. **Spec** → `.claude/specs/<n>-<name>.md`
3. **Plan** → `.claude/plans/<n>-<name>.md`
4. **Backend** (`fastapi-backend` skill) — model → schema → crud → route
5. **Contract** (`api-contracts` skill) — pin paths, shapes, status codes, error messages
6. **Frontend** (`react-frontend` skill) — client fn → useApi → section/components
7. **Tests/verify** (`testing-and-quality` skill)
