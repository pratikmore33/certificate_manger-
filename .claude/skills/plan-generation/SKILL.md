---
name: plan-generation
description: >-
  Generate a technical implementation plan from an approved spec for the
  Certification Platform. Creates .claude/plans/NN-feature-name.md (same
  number as the spec). The plan is the engineering source of truth: every
  layer named, every file identified, every business rule translated to
  code-level logic. Implementation should require zero new decisions after
  reading the plan. Run only after the spec is approved; consumed by
  fastapi-backend, react-frontend, and run-test-pipeline.
---

# Plan Generation

A plan translates an approved spec into concrete engineering decisions — the
**how**, not the what. It must name real files, real columns, real routes, and
real component props. After reading the plan a developer should be able to
implement the feature mechanically.

## Step 0 — Read before writing

Read all of these before drafting the plan:

```
.claude/specs/NN-feature-name.md                          — the approved spec
.claude/design/01-certification-platform-design.md        — canonical data model, API contract, component design
.claude/skills/fastapi-backend/SKILL.md                   — backend layering rules
.claude/skills/react-frontend/SKILL.md                    — frontend conventions
.claude/skills/api-contracts/SKILL.md                     — contract rules
.claude/skills/testing-and-quality/SKILL.md               — test conventions
.claude/skills/e2e-testing/SKILL.md                       — E2E conventions
```

Also scan existing code (if any) so the plan extends rather than conflicts with it.

## Step 1 — Map spec to design doc

For each section of the spec, find the corresponding section in the design doc:

- Problem Statement → which design doc section covers this?
- Data Requirements → design doc §4 entity definitions
- API Requirements → design doc §6 endpoint table
- UI Requirements → design doc §9 component map

Note any discrepancies between the spec and the design doc — flag them in the
plan's Open Questions section with an assumed resolution.

## Step 2 — Resolve all Open Questions

Carry every `OQ-` from the spec forward with a concrete assumed fallback. The plan
must be executable — no unresolved unknowns.

## Step 3 — Determine plan number and name

Same `NN-feature-name` as the spec. Create `.claude/plans/NN-feature-name.md`.

## Step 4 — Write the plan

Use this exact structure:

```markdown
# PLAN: <Feature Name>
**Plan ID:** NN-feature-name
**Spec:** [NN-feature-name](../specs/NN-feature-name.md)
**Design ref:** §<N> of [design doc](../design/01-certification-platform-design.md)
**Priority:** P0 / P1 / P2
**Status:** Draft

---

## Summary
<1–2 sentences: what code this plan creates and which layers it touches.>

## Open Questions (assumed fallbacks)

| OQ | From spec | Assumed in this plan |
|---|---|---|
| OQ-01 | <question> | <concrete decision — treat as definitive unless overridden> |

---

## Layer 1 — Database (`backend/app/models.py`)

### New / modified tables

For each table:

```python
class <Thing>(Base):
    __tablename__ = "<things>"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    <field>: Mapped[<type>] = mapped_column(<constraints>)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))
```

Column table:

| Column | Python type | Mapped constraints | Notes |
|---|---|---|---|
| id | int | PK, index | |
| ... | | | |

New enum values (if any):
```python
class <NewEnum>(str, Enum):
    VALUE = "VALUE"
```

> **CRITICAL:** After any model change → `rm backend/app.db` then restart uvicorn.

---

## Layer 2 — Pydantic Schemas (`backend/app/schemas.py`)

For each entity:

**`<Thing>Base`** — shared editable fields + validation
```python
class <Thing>Base(BaseModel):
    field: type = Field(<constraints>)
    model_config = {"str_strip_whitespace": True}
```

**`<Thing>Create(<Thing>Base)`** — POST body (often just `pass`)

**`<Thing>Update`** — all fields `Optional[...]`; PATCH/PUT partial-update body

**`<Thing>Response(<Thing>Base)`** — adds server-owned fields
```python
class <Thing>Response(<Thing>Base):
    id: int
    created_at: datetime
    model_config = {"from_attributes": True}
```

New `requirements.txt` entries (if any): `<package>>=<version>`

---

## Layer 3 — CRUD Helpers (`backend/app/crud.py`)

| Function | Signature | Returns | Behaviour |
|---|---|---|---|
| `get_<thing>` | `(db, id: int)` | `Thing \| None` | filter by PK |
| `get_<thing>_by_<key>` | `(db, key: str)` | `Thing \| None` | for uniqueness check |
| `list_<things>` | `(db, **filters)` | `list[Thing]` | filtered query |
| `create_<thing>` | `(db, data: ThingCreate)` | `Thing` | add/commit/refresh |
| `update_<thing>` | `(db, row: Thing, updates: ThingUpdate)` | `Thing` | exclude_unset setattr |
| `delete_<thing>` | `(db, row: Thing)` | `None` | delete/commit |

Rules: no `HTTPException`, no status codes, no re-querying what the route already fetched.

---

## Layer 4 — API Routes (`backend/app/main.py`)

For each endpoint:

```
METHOD /api/<path>
  Auth:         require_role(AppRole.<ROLE>)
  Body:         <ThingCreate | ThingUpdate | Form fields>
  Response:     status_code=<N>, response_model=<ThingResponse>

  Logic:
  1. [If operating on existing record] fetch via get_<thing>; if None → 404 "<Thing> not found"
  2. [If uniqueness check needed] check via get_<thing>_by_<key>; if hit → 409 "<user-facing message>"
  3. [State machine check] if wrong state → 400 "<user-facing message>"
  4. Call CRUD helper
  5. Write AuditLog: action=AuditAction.<ACTION>, actor_id=current_user.id,
     request_id=<id>, old_status=<old>, new_status=<new>, comment=<comment>
  6. Return <ThingResponse>.model_validate(result)
```

---

## Layer 5 — Frontend API Client (`frontend/src/api/client.js`)

New exported functions:

```js
export const get<Thing>s = () => fetchJSON('/api/<things>')
export const get<Thing> = (id) => fetchJSON(`/api/<things>/${id}`)
export const create<Thing> = (data) => fetchJSON('/api/<things>', jsonRequest('POST', data))
export const update<Thing> = (id, data) => fetchJSON(`/api/<things>/${id}`, jsonRequest('PUT', data))
export const delete<Thing> = (id) => fetchJSON(`/api/<things>/${id}`, { method: 'DELETE' })
```

For file uploads (multipart):
```js
export const submit<Thing> = (id, file, extraField) => {
  const form = new FormData()
  form.append('file', file)
  form.append('extra_field', extraField)
  return fetchJSON(`/api/<path>/${id}`, { method: 'POST', body: form, headers: {} })
}
```

---

## Layer 6 — Frontend Components & Pages

### Pages (`frontend/src/pages/`)

**`<PageName>.jsx`** (new / modified)
- Role gate: redirect if `user.app_role !== '<ROLE>'`
- Reads: `const { data: items, loading, error, refresh } = useApi(get<Thing>s)`
- Mutation state: `const [editing, setEditing] = useState(null)`, `submitting`, `formError`
- Handlers: `handleSubmit`, `handleDelete`, `handle<Action>` — all call `refresh()` on success
- Child components: list what's rendered

### Components (`frontend/src/components/`)

**`<ComponentName>.jsx`** (new / modified)
- Props: `{ prop: type, onAction: func, ... }`
- Render order: `loading → error → empty → content`
- CSS classes used: `card`, `btn-primary`, `btn-ghost`, `state`, `alert alert-error`, `empty-state`

---

## Seed / Demo Data (`backend/app/seed.py`)

Changes needed so the feature is demonstrable on first load:

| Entity | What to add | Idempotency check |
|---|---|---|
| `<Thing>` | <description> | skip if `db.query(Thing).filter_by(<key>=<val>).first()` |

---

## Acceptance Criteria → Test Targets

| AC from spec | Test type | File | What to assert |
|---|---|---|---|
| AC-01 | Backend unit | `backend/tests/test_<feature>.py` | POST returns 201, row in DB |
| AC-02 | Backend unit | `backend/tests/test_<feature>.py` | Duplicate → 409, `"detail"` contains expected text |
| AC-03 | Frontend unit | `frontend/src/components/<C>.test.jsx` | renders empty state |
| AC-04 | E2E | `tests/e2e/test_<feature>.spec.js` | Full user flow from login to outcome |

---

## Files Touched

- [ ] `backend/app/models.py` — <what changes>
- [ ] `backend/app/schemas.py` — <what changes>
- [ ] `backend/app/crud.py` — <what changes>
- [ ] `backend/app/main.py` — <what changes>
- [ ] `backend/app/seed.py` — <what changes, if any>
- [ ] `backend/requirements.txt` — <new deps, if any>
- [ ] `frontend/src/api/client.js` — <new exports>
- [ ] `frontend/src/pages/<PageName>.jsx` — <created / modified>
- [ ] `frontend/src/components/<ComponentName>.jsx` — <created / modified>
- [ ] `frontend/src/App.jsx` — <route additions, if any>

---

## Numbered Implementation Steps

Execute in this order — no step should need the next one before it's complete:

1. Add any new enum values to `backend/app/models.py`
2. Add/modify model class(es) in `backend/app/models.py`
3. Add schemas to `backend/app/schemas.py`
4. Add CRUD helpers to `backend/app/crud.py`
5. Add/modify route(s) in `backend/app/main.py` — include `AuditLog` writes
6. **`rm backend/app.db`** → `uvicorn app.main:app --reload`
7. Smoke-test every endpoint at `http://localhost:8000/docs`
8. Add client exports to `frontend/src/api/client.js`
9. Build component(s) in `frontend/src/components/`
10. Build/modify page(s) in `frontend/src/pages/`
11. Wire new routes in `frontend/src/App.jsx`
12. Update seed data in `backend/app/seed.py` (if needed) → restart uvicorn
13. `cd frontend && npm run dev` → manual end-to-end walkthrough
14. Run test suite (see testing-and-quality + e2e-testing skills)

---

## Verification Checklist

- [ ] `rm backend/app.db && uvicorn ...` — clean start, no errors, tables created
- [ ] Each endpoint returns documented status codes (test via `/docs`)
- [ ] Happy path end-to-end in browser — correct data shown, refresh works
- [ ] 404 path returns `{"detail": "<exact message>"}` 
- [ ] 409 path returns `{"detail": "<exact message>"}`
- [ ] 400 path (invalid state transition) returns `{"detail": "<exact message>"}`
- [ ] AuditLog entry created for every state change
- [ ] All spec ACs are satisfied
- [ ] No regressions in existing features
```

## Tips

- Every column name, route path, and component name must come from the design doc.
  If you need to add something not in the design doc, add a note in the Open Questions
  section and confirm it with the user before writing the plan.
- The "Acceptance Criteria → Test Targets" table is what the `test-plan-agent` reads
  to generate the test plan. Make it precise.
- AuditLog writes are easy to forget — include them explicitly in every state-changing
  route in Layer 4.
- The Files Touched checklist is what the `review-agent` uses to verify test coverage.
  Keep it complete.
