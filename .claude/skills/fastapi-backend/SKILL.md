---
name: fastapi-backend
description: >-
  Technical recipe and conventions for implementing backend functionality in
  this repo's FastAPI + SQLAlchemy + SQLite service (`backend/`). Use whenever
  the task touches backend code — adding or editing an API endpoint, a database
  model, a Pydantic schema, CRUD/query logic, validation, error handling,
  CORS/config, or the DB lifecycle — even if the user only says "add an
  endpoint", "store X in the database", "the API should…", or names a file under
  `backend/app/`. Start by resolving the data-shape questions below, then build
  bottom-up through the layers. For the request/response contract shared with the
  frontend see `api-contracts`; for tests see `testing-and-quality`.
---

# FastAPI backend implementation

The backend is a deliberately layered app. Every request flows through the same
layers; new work slots into that flow rather than collapsing it, so HTTP
concerns, validation, and data access stay separable.

```
main.py      routes   — HTTP: status codes, existence checks, conflict checks
schemas.py   Pydantic — request/response shapes + input validation
crud.py      DB access — thin query/mutation helpers, no HTTP awareness
models.py    ORM      — SQLAlchemy table definitions
database.py  engine + Base + get_db session dependency (rarely changes)
config.py    settings via pydantic-settings (.env overrides)
```

## Resolve these before writing code

Get the data shape right up front — it's the expensive thing to change later
(no migrations; see lifecycle). Ask the user, or state your assumption, for:

- **Fields & types.** Exactly which columns, which are required vs optional, and
  defaults? "At minimum name + email" usually means *decide the rest now*.
- **Natural keys / uniqueness.** Any field that must be unique (→ unique index +
  a 409 conflict path)? What's the user-facing message on collision?
- **Update semantics.** Partial update (PATCH-like, only supplied fields change)
  or full replacement? This repo defaults to partial.
- **Validation rules.** Formats (email, ranges, non-empty), and what's enforced
  server-side vs trusted from the client.
- **Lifecycle.** Hard delete or soft deactivate? Any seed/default rows needed?
- **Auth.** Open endpoint or gated? (Repo currently has no auth — confirm that's
  acceptable rather than silently assuming.)

If several are unanswered, that's a signal to write/extend a spec first — see
`fullstack-app-workflow`.

## The recipe (build bottom-up)

Mirror the existing `User` resource — it's the worked reference.

1. **Model** (`models.py`) — typed `Mapped[...]` columns via `mapped_column(...)`.
   `unique=True, index=True` for natural keys; timestamps via
   `default=lambda: datetime.now(timezone.utc)`.
2. **Schema** (`schemas.py`) — split by purpose: a `…Base` (shared editable
   fields + validation: `Field(min_length=1)`, `EmailStr`,
   `model_config = {"str_strip_whitespace": True}`), `…Create` (POST body, often
   just `pass`), `…Update` (**every field optional** so PUT is partial), and
   `…Response` (adds server-owned `id`/`created_at` + `model_config =
   {"from_attributes": True}` to serialize ORM objects).
3. **CRUD** (`crud.py`) — thin functions taking `Session` first, returning ORM
   objects or `None`. **No `HTTPException`, no status codes.** A "fetch one"
   returns `None` when absent; the route decides that's a 404. Add a
   `get_<thing>_by_<natural_key>` when the route needs a uniqueness check.
4. **Route** (`main.py`) — the path operation owns **all** HTTP concerns. Inject
   `db: Session = Depends(get_db)`, set `response_model=` (+ `status_code=` for
   non-200s), call the CRUD helper, and translate domain facts to HTTP via
   `HTTPException`.

## Rules that matter here

**Routes own HTTP; CRUD stays thin.** When an endpoint operates on an existing
record, fetch it in the route, raise `404` if missing, then hand the ORM object
to the CRUD mutator — don't make CRUD re-query or raise. See
`update_existing_user` / `delete_existing_user` calling `update_user(db, record, …)`.

**Partial updates use `exclude_unset`.** `update_user` does
`updates.model_dump(exclude_unset=True)` and `setattr`s only provided fields —
which is why `…Update` fields are all optional. A PUT that omits a field leaves
it untouched, never nulls it.

**Uniqueness conflicts are 409, not 500.** Query for a collision before
create/key-change and raise `HTTPException(409, "<plain message>")`. On update,
only check when the key changed and ignore the record's own row
(`existing.id != user_id`). Don't lean on the DB `UNIQUE` constraint for a
friendly error.

**Status codes:** `201` create, `204` delete (`Response(status_code=204)`, no
body), `404` missing, `409` conflict. **Validation lives in schemas, not routes**
— FastAPI returns 422 automatically.

## Database lifecycle — read before changing a model

There are **no migrations**. On startup the `lifespan` handler runs
`Base.metadata.create_all` (creates *missing* tables only) plus seed helpers.
Because `create_all` never alters an existing table, **editing a model does not
change `backend/app.db`** — the running schema is stale until you recreate it:

```bash
rm backend/app.db   # then restart uvicorn — tables recreated + reseeded
```

Surface this to the user whenever a change alters a model. For default rows, add
an idempotent seed helper (see `seed_welcome_message`, which inserts only when
the table is empty) and call it from `lifespan`.

## Dependencies & running

New runtime packages go in `backend/requirements.txt` with a `>=` floor.
(`EmailStr` already pulls in `email-validator`.)

```bash
cd backend && source .venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000   # docs at /docs
```

`--reload` picks up code edits; schema changes still need the DB reset above.

## Example: `GET /api/users/search?email=`

```python
# crud.py — thin, returns None when absent
def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()

# main.py — route owns the 404
@app.get("/api/users/search", response_model=UserResponse)
def search_user_by_email(email: EmailStr, db: Session = Depends(get_db)):
    record = get_user_by_email(db, email)
    if not record:
        raise HTTPException(status_code=404, detail="User not found")
    return record
```
