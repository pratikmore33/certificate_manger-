---
name: api-contracts
description: >-
  How to design and keep in sync the HTTP contract between this repo's FastAPI
  backend and React frontend — endpoint paths, request/response shapes, status
  codes, and the error envelope. Use whenever a change spans both sides or could
  drift them apart: adding/renaming an endpoint, changing a request or response
  field, altering status codes or error messages, or wiring the frontend
  `client.js` to backend routes. Also use when the user says "the frontend and
  backend disagree", "the shape changed", "update the client to match the API",
  or is reviewing an end-to-end slice. Pin the contract first, then implement
  each side via `fastapi-backend` and `react-frontend`.
---

# API contracts (frontend ⇄ backend seam)

The two services are independent processes that agree only on HTTP. Most
full-stack bugs here are *contract drift*: the backend returns one shape and the
frontend expects another. This skill is about defining that contract explicitly
and changing both sides together.

The contract surface, and who is the source of truth for each part:

| Contract element | Source of truth | Frontend mirror |
|---|---|---|
| Path + method | `main.py` route decorator | `client.js` exported fn |
| Request body shape | `schemas.py` `…Create`/`…Update` | object passed to the client fn |
| Response body shape | `schemas.py` `…Response` | what components read off `data` |
| Status codes | route (`status_code=`, `HTTPException`) | handled by `fetchJSON` |
| Error message | `HTTPException(detail=...)` / Pydantic 422 | shown as `err.message` |

## Pin the contract before coding either side

For each endpoint, write down (in the spec/plan, or at least in your head):

1. **Method + path** — RESTful under `/api/<resource>` (`GET` list, `POST`
   create, `GET/{id}`, `PUT/{id}`, `DELETE/{id}`). Match the existing `users`
   routes.
2. **Request body** — which fields, required vs optional. Create takes the full
   `…Create`; update takes a **partial** `…Update` (any subset).
3. **Response body** — exact fields and types, including server-owned ones
   (`id`, `created_at`). The frontend will read precisely these names.
4. **Status codes** — `200` read, `201` create, `204` delete (no body),
   `404` missing, `409` conflict, `422` validation (automatic).
5. **Error message** — the human-readable string the UI will surface for each
   failure path. Decide it here so backend and frontend don't invent different
   wording.

## The error envelope is fixed — rely on it

The whole app depends on one error shape, so don't deviate from it:

- Backend raises `HTTPException(status_code, detail="plain message")` → body is
  `{"detail": "..."}`. Use **plain, user-facing** wording in `detail` (e.g.
  `"A user with this email already exists."`), because it reaches the UI verbatim.
- Pydantic validation (422) returns `{"detail": [ {...}, ... ]}` — an array.
- The frontend `fetchJSON` already unwraps both: scalar `detail` → the message;
  array `detail` → each `.msg` joined with `"; "`; missing → `HTTP <status>`.
  `204` → resolves to `null`.

Because of this, **the frontend never branches on status codes or re-parses
bodies** — it `catch`es and shows `err.message`. So a new failure mode just needs
a good `detail` string on the backend; the frontend surfaces it for free.

## Keeping the two sides in sync

When you change one side, the other almost always needs a matching edit:

- **New endpoint** → add the route (`fastapi-backend`) **and** a `client.js`
  export the same turn. A backend endpoint with no client function is invisible
  to the UI; a client function with no route 404s.
- **Renamed/retyped response field** → update every component that reads
  `data.<field>` (grep `src/` for the old name). The backend won't warn you.
- **New required request field** → update the `…Create` schema, the form fields,
  the client payload, and client-side validation together.
- **Changed status code / message** → check whether any UI copy or `confirm`/
  `alert` text assumed the old behavior.

Whenever you touch a response shape, **grep the frontend for the field name**
before declaring done — drift is silent until runtime.

## Verifying the contract end to end

1. Backend: exercise the endpoint at `http://localhost:8000/docs` — confirm the
   request/response schema and each status code (success, 404, 409, 422).
2. Frontend: drive the UI (preview tools) and confirm the happy path renders the
   expected fields and each error path shows the intended `detail` message.

A mismatch in field name or status almost always shows up as either a blank/
`undefined` value in the UI or a generic `HTTP 4xx` message instead of the
intended wording.
