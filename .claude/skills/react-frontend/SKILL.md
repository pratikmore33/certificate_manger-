---
name: react-frontend
description: >-
  Technical recipe and conventions for implementing frontend functionality in
  this repo's React 18 + Vite app (`frontend/`). Use whenever the task touches
  frontend code — calling a backend endpoint, adding or editing a component,
  fetching/displaying data, building a form, wiring up create/edit/delete UI,
  handling loading/error/empty states, or surfacing API errors — even if the
  user only says "show X on the page", "add a button that calls the API", "make
  a form for Y", or names a file under `frontend/src/`. Resolve the UI-shape
  questions below first, then reuse the existing primitives. For the endpoint
  contract see `api-contracts`; for tests see `testing-and-quality`.
---

# React frontend implementation

Small React + Vite app with a clean split between API access, data-fetching
state, and presentation. Reuse the existing primitives rather than introducing
new fetching or state patterns.

```
src/api/client.js   one fetchJSON helper + one exported fn per endpoint
src/App.jsx         useApi hook (read state) + section components (mutation state)
src/components/      presentational pieces — receive data/handlers via props
```

There is **no** external data/state library (no React Query, Redux, axios).
Don't add one for a feature unless the user asks — the hand-rolled `useApi` +
`refresh()` pattern is the house style.

## Resolve these before writing code

- **Which states render?** loading, error, empty, and content are all distinct —
  confirm the empty-state copy and whether error is inline or a banner.
- **Read or mutate?** Reads use `useApi`. Mutations (create/edit/delete) need a
  section component that owns form/submit/error state.
- **Form fields & client validation.** Which fields, which required, what counts
  as valid client-side (the server validates too — see error handling).
- **Optimistic vs refetch.** Default is refetch-after-mutation. Only do
  optimistic updates if the user asks.
- **Destructive confirmation.** Should delete prompt before firing?

## Recipe for calling a new endpoint

1. **Client function** (`src/api/client.js`) — one named export per endpoint via
   `fetchJSON`. GETs are a bare path; mutations use `jsonRequest(method, body)`:

   ```js
   export const getThings = () => fetchJSON('/api/things')
   export const createThing = (data) => fetchJSON('/api/things', jsonRequest('POST', data))
   export const updateThing = (id, data) => fetchJSON(`/api/things/${id}`, jsonRequest('PUT', data))
   export const deleteThing = (id) => fetchJSON(`/api/things/${id}`, { method: 'DELETE' })
   ```

   Never hand-write `fetch`, headers, base URLs, or error parsing in components —
   `fetchJSON` does all of it.

2. **Read with `useApi`** — returns `{ data, loading, error, refresh }` and
   fetches on mount: `const { data: things, loading, error, refresh } = useApi(getThings)`.
   Pass those straight to a presentational component.

3. **Render presentationally** (`src/components/`) — "dumb" components take data +
   callbacks via props, own no fetching, and handle the display states in this
   order — `loading → error → empty → content` (match `UserList`):

   ```js
   if (loading) return <p className="state loading">Loading…</p>
   if (error) return <p className="state error">Error: {error}</p>
   if (!items || items.length === 0) return <p className="empty-state">No items yet</p>
   ```

## Mutations: the section-component pattern

`useApi` covers reads. For create/edit/delete, wrap the read hook in a "section"
component that owns mutation state — `UsersSection` in `App.jsx` is the reference.
The defining rule:

**After a successful mutation, call `refresh()` — don't hand-mutate local state.**
The list is re-fetched so the server stays the source of truth. This trades a
round-trip for simplicity and correctness; keep it unless asked for optimistic UI.

Local state alongside the read hook:
- `editing` — `null` (closed), `{}` (creating), or the record (editing); derive
  `isEditing = editing && editing.id`.
- `submitting` — disables the form while a mutation is in flight.
- `formError` — caught `err.message` from a failed mutation, shown in the form.

```js
async function handleSubmit(values) {
  setSubmitting(true); setFormError(null)
  try {
    if (editing?.id) await updateThing(editing.id, values)
    else await createThing(values)
    setEditing(null)
    refresh()                       // re-fetch, don't splice local state
  } catch (err) {
    setFormError(err.message)       // fetchJSON already gave a readable message
  } finally {
    setSubmitting(false)
  }
}
```

Destructive actions confirm with `window.confirm(...)` and surface failures with
`window.alert(err.message)` (see `handleDelete`) — no modal library.

## Forms — follow `UserForm`

Controlled form holding its own `values` and `fieldErrors`. Copy these points:
- Seed from an `initialValues` prop and **re-sync in a `useEffect` keyed on
  `initialValues`** so one form instance serves both create and edit.
- Validate client-side in a `validate()` that fills `fieldErrors`; bail on submit
  if it fails. This is fast UX feedback — the server still validates and its
  message returns via the form-level `error` prop, so client checks needn't be
  exhaustive.
- Trim values before `onSubmit`. Disable inputs + submit on `submitting`; show a
  "Saving…" label.
- Take `onSubmit`, `onCancel`, `submitLabel`, `submitting`, `error` as props — the
  form doesn't know about the API.

## Error handling — already solved by `fetchJSON`

`fetchJSON` normalizes every backend failure into a thrown `Error` with a usable
`.message`: FastAPI `{ "detail": "..." }` → `err.message`; Pydantic 422 arrays →
flattened to one `"; "`-joined string; no detail → `HTTP <status>: <statusText>`;
`204 No Content` → resolves to `null`. So in UI code just `catch (err)` and show
`err.message` — don't re-parse responses or branch on status in components.

## Styling, config, running

Plain CSS in `src/index.css` with semantic classes (`card`, `state`,
`btn-primary`, `btn-ghost`, `btn-sm`, `alert alert-error`, `field-error`,
`empty-state`). Reuse them; add new ones in the same flat style — no inline
styles or CSS framework.

Backend base URL comes from `VITE_API_BASE_URL` (`frontend/.env`, default
`http://localhost:8000`), read once in `client.js` — don't hardcode URLs elsewhere.

```bash
cd frontend && npm run dev    # HMR on http://localhost:5173
npm run build                 # production build
```
