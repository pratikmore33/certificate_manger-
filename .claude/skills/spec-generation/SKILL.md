---
name: spec-generation
description: >-
  Generate a complete feature spec document for the Certification Platform.
  Use whenever a feature needs to be specced before implementation — invoke
  before plan-generation and before any code is written. Reads the PRD and
  design doc, interviews the user for genuine gaps, and writes
  .claude/specs/NN-feature-name.md. Maps directly to a PRD user story or
  section; every AC it produces becomes a test target.
---

# Spec Generation

A spec is the product-level contract for a feature: **what** we're building and
**why**, written in plain language. It contains no code, no schemas, no endpoints —
those belong in the plan (`plan-generation`). A non-engineer should be able to
read it and agree with it.

## Step 0 — Read before writing

Always read both of these before generating a spec:

```
.claude/prd/problem_staement_prd.md          — requirements, priority tiers, user stories, AC
.claude/design/01-certification-platform-design.md — data model, API surface, UI screens
```

Also check `.claude/specs/` to see what's already been specced — avoid overlap.

## Step 1 — Identify the feature slice

Locate the feature in the PRD:
- Which section (§4, §5, §6…)?
- Which priority tier (P0 / P1 / P2)?
- Which user story numbers (US-1…US-14)?
- Which personas are involved (Employee / Manager / Admin)?

## Step 2 — Interview to fill genuine gaps

Ask the user only about things the PRD and design doc don't already answer.
Use `AskUserQuestion` to present choices; don't interrogate one at a time.

Questions that commonly have gaps:

- **Scope boundary** — what's definitely in vs definitely out for THIS slice vs adjacent slices?
- **Demo data** — does any seeded scenario need to exist for this feature on first load?
- **Error copy** — what exact user-facing messages for 409/400 failures?
- **Edge case priority** — which error paths are P0 for the demo vs nice-to-have?
- **UI interaction detail** — e.g. inline edit vs modal, confirm before delete, etc.

Record anything the user declines to answer as an **Open Question** with an assumed fallback.

## Step 3 — Determine the spec number

List files in `.claude/specs/`. The next number is `max existing N + 1`, zero-padded
to 2 digits (01, 02, 03 …). If the folder is empty, start at `01`.

## Step 4 — Write the spec

Create `.claude/specs/NN-feature-name.md` (kebab-case) using this exact template:

```markdown
# SPEC: <Feature Name>
**Spec ID:** NN-feature-name
**PRD Reference:** §<section number> — <section title> | US-<N>
**Priority:** P0 / P1 / P2
**Personas:** Employee | Manager | Admin (list all that interact with this feature)
**Status:** Draft

---

## Problem Statement

<2–4 sentences: what's missing or broken today for which persona, and what
capability this feature unlocks. Explain the "why" — not the "how".>

## User Stories

- As a <role>, I can <action> so that <benefit>.
- ... (one per distinct capability; cover the full lifecycle relevant to this slice)

## Acceptance Criteria

Every AC must be:
- Concretely checkable (no vague language like "works correctly")
- Written from the user's perspective
- Cover both happy paths and the important failure/edge paths
- Labelled AC-NN for traceability into the plan and test suite

**Happy paths:**
- AC-01: Given <precondition>, When <user action>, Then <observable outcome>.
- AC-02: ...

**Error and edge cases:**
- AC-NN: Given <invalid state / missing input>, When <action>, Then <system response — exact copy or behaviour>.
- ...

**Audit / side effects (if applicable):**
- AC-NN: Given <any state change above>, Then an audit log entry is created with actor + timestamp + action.

## Data Requirements

What entities and fields this feature reads or writes. Reference design doc §4 —
do NOT re-define the full model, only call out the relevant columns and any delta.

**Reads from:**
- `Entity.field` — purpose

**Writes to / creates:**
- `Entity.field` — what gets set and when

**New fields or enum values (if any):**
- `Entity.new_field: type` — reason

## API Requirements

Endpoints this feature requires. Reference design doc §6 — only note what's
needed for this slice and any deviations from the design.

| Method | Path | Role | Purpose |
|---|---|---|---|
| ... | ... | ... | ... |

## UI Requirements

Screens and key interactions this feature touches. Reference design doc §9.

- **Screen:** `<Name>` — what changes or is new on it
- **Interaction:** Clicking / submitting / uploading X → what happens
- **States:** loading / error / empty / content as applicable

## Business Rules & Validations

Explicit rules not derivable from "just follow the data model":

- BR-01: <rule — e.g. "A reimbursement can only be submitted when status=APPROVED and completion_status=COMPLETED">
- ...

## Out of Scope

Things this spec explicitly does NOT include (prevents quiet scope creep):

- <Feature / behaviour excluded>
- ...

## Open Questions

Genuine unknowns. Each one is carried into the plan with an assumed fallback so
implementation isn't blocked.

- OQ-01: <question> — *Assumed: <fallback for plan purposes>*
- ...
```

## Step 5 — Sign-off

Show the draft spec to the user and ask for explicit approval before proceeding to
`plan-generation`. Update `Status: Approved` once confirmed.

## Rules

- Never invent data fields, endpoints, or UI that aren't in the PRD or design doc
  without flagging them as additions.
- Every AC must be independently testable — if you can't describe a test for it,
  rewrite the AC.
- Keep Out of Scope non-trivial — it's the boundary that keeps the slice shippable.
- The spec is the contract the `review-agent` uses when scoring test coverage. Write
  ACs precisely.
