---
name: fullstack-app-workflow
description: >-
  The end-to-end workflow for delivering a feature across this repo's FastAPI
  backend and React frontend — interview the user to nail requirements, write a
  spec and an implementation plan, then build and verify the slice through the
  layer skills. Use whenever the request is a whole feature or capability rather
  than a single edit: "add user management", "build a comments feature", "let
  admins do X", "I want the app to support Y", or any ask vague enough that the
  data model, endpoints, and UI aren't all obvious yet. Its main job is
  generating the RIGHT spec by asking the right questions before any code is
  written. Delegates implementation to `fastapi-backend`, `react-frontend`,
  `api-contracts`, and `testing-and-quality`.
---

# Full-stack feature workflow

This repo builds features **spec-first**. The single most valuable thing this
workflow does is convert a fuzzy request into a precise spec by asking the right
questions *before* code exists — because the data model and API contract are the
expensive things to change later (there are no DB migrations; see
`fastapi-backend`).

The pipeline, and which skill/agent owns each step:

```
1. Interview   → resolve requirements (this skill)
2. Spec        → .claude/specs/NN-name.md     (spec-generation skill / spec-writer agent)
3. Plan        → .claude/plans/NN-name.md     (plan-generation skill / plan-writer agent)
4. Backend     → fastapi-backend skill
5. Contract    → api-contracts skill  (pin endpoints/shapes the two sides share)
6. Frontend    → react-frontend skill
7. Tests       → test-writter agent (writes) → test-runner agent (runs + reports)
                 OR run-test-pipeline skill (orchestrated 3-agent loop)
8. Code review → /code-review-feature NN-name
```

You don't always run all eight — a small, well-specified feature can skip
straight to step 4. But never skip the interview when the request is ambiguous.

## Step 1 — Interview: ask the right questions

Drive the conversation to resolve the decisions that shape the data model and
contract. **Surface the open decisions to the user as interactive questions and
wait for their answers before writing the spec** — do not silently assume
defaults, and do not defer a decision to Open Questions that the user could
simply answer now. Use the `AskUserQuestion` tool to present the high-leverage
choices (with a recommended option offered first); batch related decisions into
one round rather than interrogating one at a time. Only when the user declines,
dismisses, or genuinely can't answer should you record the item as an **Open
Question** with an assumed fallback. The questions that have actually mattered in
this codebase:

- **Entity & fields** — what's the thing, and exactly which fields? Which are
  required vs optional? Types and defaults?
- **Identity & uniqueness** — what makes a record unique (→ unique constraint +
  409 conflict path)? What's the user-facing conflict message?
- **Operations** — which of create / read-list / read-one / update / delete are
  actually needed? Is update partial or full-replace?
- **Validation** — formats and constraints (email, non-empty, ranges); what's
  enforced server-side.
- **Lifecycle** — hard delete or soft deactivate? Any seed/default data? Can a
  removed record's unique key be reused?
- **Scale & access** — simple full list or paging/sort/filter? Open endpoints or
  gated (the repo currently has no auth — confirm that's acceptable)?

Capture answers you couldn't get as **Open Questions** with an assumed fallback
— that keeps the plan executable instead of blocked.

## Step 2 — Write the spec

Create `.claude/specs/<n>-<name>.md` (next integer `<n>`, kebab-case `<name>`)
following the template in `references/spec-template.md`. The spec is
product-level — *what and why*, no code. Sections: Problem Statement, User
Stories, Acceptance Criteria, Out of Scope, Open Questions. Get the user to sign
off before planning.

## Step 3 — Write the plan

Create `.claude/plans/<n>-<name>.md` following `references/plan-template.md`. The
plan is the technical design — it translates the spec into the existing layering
(`models → schemas → crud → main`) and frontend conventions (`fetchJSON` +
`useApi`). Carry the spec's Open Questions forward, each with the fallback the
plan assumes. End with verifiable Acceptance Criteria, a Files Touched list, and
a Verification section.

## Steps 4–7 — Implement and verify

Build in dependency order, leaning on the layer skills (don't restate their
rules here):

1. **Backend** (`fastapi-backend`) — model → schema → crud → route, bottom-up.
   Remember the **delete-`app.db`** step after a model change.
2. **Contract** (`api-contracts`) — pin paths, request/response shapes, status
   codes, and error messages the frontend will mirror.
3. **Frontend** (`react-frontend`) — client fn → `useApi` → section/components,
   `refresh()` after mutations.
4. **Tests & verify** (`testing-and-quality`) — cover the error/edge paths the
   plan's acceptance criteria call out; then drive the app end-to-end (delete
   `app.db`, start both servers, exercise happy + error paths, screenshot).

## When to use which skill alone

If the user's request is already a single, well-scoped edit, skip this workflow
and go straight to the relevant layer skill. This workflow earns its keep when
the request is a *feature* and the right questions haven't been asked yet.
