---
name: testing-and-quality
description: >-
  How to add and structure automated tests and quality checks for this
  FastAPI + React repo, which currently has NO test suite or linter. Use
  whenever the user wants to test, add coverage, verify correctness
  programmatically, prevent regressions, or set up CI/linting — e.g. "write
  tests for the users endpoints", "add a test that the duplicate email is
  rejected", "set up pytest", "test this component", "make sure this doesn't
  break again". Establishes pytest (backend) and Vitest + React Testing Library
  (frontend), and defines what's worth testing. For running the app by hand
  instead, use the built-in verify/run skills.
---

# Testing & quality

This repo ships with **no tests, no linter, and no CI** — the README and
CLAUDE.md both say so. So the first test task in either service is also a
*setup* task: install the tooling, add one runnable example, then grow coverage.
Don't assume a runner exists — check, and scaffold if it doesn't.

Standard stack for this app:
- **Backend:** `pytest` + FastAPI's `TestClient` (Starlette/httpx under the hood).
- **Frontend:** `Vitest` + React Testing Library (the natural fit for Vite).

## What's worth testing here

Test the behavior that the conventions in `fastapi-backend` / `react-frontend`
deliberately encode — that's where regressions hurt and where the value is. Lead
with the **error and edge paths**, since the happy path tends to break loudly
while edge cases break silently:

- **Status-code contract** (see `api-contracts`): `201` on create, `204` on
  delete, `404` on missing, `409` on duplicate natural key, `422` on invalid
  input. Each deserves a test.
- **Validation**: blank required field and malformed email are rejected and the
  record is not persisted.
- **Partial update**: a `PUT` with one field changes only that field and leaves
  others intact (this is the `exclude_unset` behavior — easy to regress).
- **Uniqueness**: second create with an existing email → 409; updating a user to
  its *own* email is allowed.
- **Frontend states**: a component renders loading, error, empty, and content
  branches; a form blocks submit on invalid input and shows the server `detail`
  on a rejected mutation.

Don't chase a coverage number or test framework glue — test the rules a future
edit could plausibly break.

## Backend: pytest + TestClient

Setup (one-time):
```bash
cd backend && source .venv/bin/activate
pip install pytest httpx
echo "pytest>=8.0.0" >> requirements.txt   # add httpx too if not already pulled in
```

Use a **separate, disposable database per test run** — never the dev `app.db`.
Point `database_url` at a temp SQLite file (or `sqlite:///:memory:` with a
shared connection) via the `Settings` env override, create tables with
`Base.metadata.create_all`, and override the `get_db` dependency so the app uses
the test session. Tear down between tests so cases don't leak state.

```python
# backend/tests/test_users.py (sketch)
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)   # real wiring: override get_db onto a temp DB first

def test_create_then_duplicate_email_conflicts():
    r = client.post("/api/users", json={"name": "Ada", "email": "ada@x.io"})
    assert r.status_code == 201
    dup = client.post("/api/users", json={"name": "Ada2", "email": "ada@x.io"})
    assert dup.status_code == 409
    assert "already exists" in dup.json()["detail"]

def test_invalid_email_rejected():
    r = client.post("/api/users", json={"name": "X", "email": "not-an-email"})
    assert r.status_code == 422
```

Run: `pytest` (or `pytest backend/tests/test_users.py::test_invalid_email_rejected`
for a single test). Keep tests under `backend/tests/`.

## Frontend: Vitest + React Testing Library

Setup (one-time):
```bash
cd frontend
npm install -D vitest @testing-library/react @testing-library/jest-dom \
  @testing-library/user-event jsdom
```
Add `"test": "vitest"` to `package.json` scripts and set `test.environment:
'jsdom'` in `vite.config.js`.

Test components as a user sees them: render with props, assert on visible text /
roles, not implementation details. **Mock the API layer** (`src/api/client.js`)
rather than the network — the components only ever call those exported functions.

```js
// frontend/src/components/UserList.test.jsx (sketch)
import { render, screen } from '@testing-library/react'
import UserList from './UserList'

test('shows empty state when there are no users', () => {
  render(<UserList users={[]} loading={false} error={null} />)
  expect(screen.getByText('No users yet')).toBeInTheDocument()
})

test('shows the error message', () => {
  render(<UserList users={null} loading={false} error="boom" />)
  expect(screen.getByText(/boom/)).toBeInTheDocument()
})
```

Run: `npm test` (or `npx vitest run path/to/file` for one file).

## Linting / formatting (optional, if the user wants it)

None is configured. If asked, the conventional additions are **Ruff** for the
Python backend and **ESLint + Prettier** for the frontend. Introduce them as a
separate, explicit step — adding a linter to an unlinted repo produces a large
first diff, so confirm scope before running an autofix across everything.

## Where this fits

After implementing a slice via `fastapi-backend` / `react-frontend`, tests are
the durable proof that the contract (`api-contracts`) holds. The
`fullstack-app-workflow` references this skill as its verification step.
