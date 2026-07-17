# Plan Template — Certification Platform

Copy into `.claude/plans/NN-feature-name.md` (same NN as the spec). The plan is
the **technical source of truth** — it translates the spec into real files, columns,
routes, and component props. After reading the plan, implementation should be mechanical.

See `plan-generation` skill for the full procedure.

```markdown
# PLAN: <Feature Name>
**Plan ID:** NN-feature-name
**Spec:** [NN-feature-name](../specs/NN-feature-name.md)
**Design ref:** §<N> of [design doc](../design/01-certification-platform-design.md)
**Priority:** P0 / P1 / P2
**Status:** Draft

---

## Summary
<1–2 sentences: what code this plan creates, which layers it touches.>

## Open Questions (assumed fallbacks)

| OQ | From spec | Assumed in this plan |
|---|---|---|
| OQ-01 | <question> | <concrete decision> |

---

## Layer 1 — Database (`backend/app/models.py`)

| Column | Python type | Constraints | Notes |
|---|---|---|---|
| id | int | PK, index | |
| ... | | | |

New enum values (if any):  
New FK relationships (if any):

> **After any model change:** `rm backend/app.db` → restart uvicorn

---

## Layer 2 — Pydantic Schemas (`backend/app/schemas.py`)

- **`<Thing>Base`** — shared fields + validation (`Field(min_length=1)`, `EmailStr`, etc.)
- **`<Thing>Create`** — POST body (extends Base)
- **`<Thing>Update`** — all fields `Optional[...]`; partial update via `exclude_unset`
- **`<Thing>Response`** — adds `id`/timestamps; `model_config = {"from_attributes": True}`

New `requirements.txt` deps (if any): `<package>>=<version>`

---

## Layer 3 — CRUD (`backend/app/crud.py`)

| Function | Signature | Returns | Notes |
|---|---|---|---|
| `get_<thing>` | `(db, id)` | `Thing \| None` | fetch by PK |
| `get_<thing>_by_<key>` | `(db, key)` | `Thing \| None` | uniqueness check |
| `list_<things>` | `(db, **filters)` | `list[Thing]` | filtered query |
| `create_<thing>` | `(db, data)` | `Thing` | add/commit/refresh |
| `update_<thing>` | `(db, row, updates)` | `Thing` | exclude_unset setattr |
| `delete_<thing>` | `(db, row)` | `None` | delete/commit |

No `HTTPException`, no status codes, no re-querying what the route already fetched.

---

## Layer 4 — Routes (`backend/app/main.py`)

For each endpoint:
```
METHOD /api/<path>
  Auth: require_role(AppRole.<ROLE>)
  Body: <Schema>
  Response: status_code=<N>, response_model=<Schema>
  404 check: if not record → HTTPException(404, "<message>")
  409 check: if collision → HTTPException(409, "<user-facing message>")
  400 check: if bad state → HTTPException(400, "<user-facing message>")
  AuditLog: action=AuditAction.<X>, actor_id=current_user.id, old=..., new=...
```

---

## Layer 5 — Frontend Client (`frontend/src/api/client.js`)

```js
export const get<Thing>s = () => fetchJSON('/api/<things>')
export const create<Thing> = (data) => fetchJSON('/api/<things>', jsonRequest('POST', data))
// ... one export per endpoint
```

---

## Layer 6 — Frontend Components & Pages

**`frontend/src/pages/<PageName>.jsx`**
- Reads: `useApi(get<Thing>s)`
- Mutations: `handleSubmit`, `handleDelete` — call `refresh()` on success
- Renders: list all child components

**`frontend/src/components/<ComponentName>.jsx`**
- Props: `{ items, loading, error, onAction }`
- States: loading → error → empty → content

---

## Seed / Demo Data (`backend/app/seed.py`)

| Entity | What to add | Idempotency |
|---|---|---|
| `<Thing>` | description | skip if `filter_by(key=val).first()` |

---

## AC → Test Targets

| AC | Test type | File | Assert |
|---|---|---|---|
| AC-01 | Backend unit | `backend/tests/test_NN_feature.py` | POST 201, row in DB |
| AC-02 | Backend unit | `backend/tests/test_NN_feature.py` | 409 + detail text |
| AC-NN | Frontend unit | `frontend/src/components/X.test.jsx` | empty state renders |
| AC-NN | E2E | `tests/e2e/NN-feature.spec.js` | full flow visible in browser |

---

## Files Touched

- [ ] `backend/app/models.py`
- [ ] `backend/app/schemas.py`
- [ ] `backend/app/crud.py`
- [ ] `backend/app/main.py`
- [ ] `backend/app/seed.py`
- [ ] `backend/requirements.txt`
- [ ] `frontend/src/api/client.js`
- [ ] `frontend/src/pages/<PageName>.jsx`
- [ ] `frontend/src/components/<ComponentName>.jsx`
- [ ] `frontend/src/App.jsx`

---

## Implementation Steps

1. Add enum values to `models.py`
2. Add/modify model class(es) in `models.py`
3. Add schemas to `schemas.py`
4. Add CRUD helpers to `crud.py`
5. Add routes to `main.py` (with AuditLog writes)
6. `rm backend/app.db` → restart uvicorn
7. Smoke-test at `/docs`
8. Add client exports to `client.js`
9. Build component(s)
10. Build/modify page(s) + wire route in `App.jsx`
11. Update seed data (if needed) → restart
12. Manual end-to-end walkthrough
13. Run `test-writter` → `test-runner` to verify

---

## Verification Checklist

- [ ] Clean start — no errors on `uvicorn` boot
- [ ] Each endpoint returns correct status codes
- [ ] Happy path works end-to-end in browser
- [ ] 404 / 409 / 400 return correct `detail` messages
- [ ] AuditLog entries created for all state changes
- [ ] All spec ACs satisfied
- [ ] No regressions in existing features
```
