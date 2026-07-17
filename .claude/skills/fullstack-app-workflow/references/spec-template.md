# Spec Template — Certification Platform

Copy into `.claude/specs/NN-feature-name.md` (same NN as the plan). Fill in every
section. The spec is **product-level** — what and why, plain language. No code,
no schemas, no endpoints. Every AC must be independently testable.

See `spec-generation` skill for the full procedure, including how to interview the
user and how to number the spec file.

```markdown
# SPEC: <Feature Name>
**Spec ID:** NN-feature-name
**PRD Reference:** §<section number> — <section title> | US-<N>
**Priority:** P0 / P1 / P2
**Personas:** Employee | Manager | Admin
**Status:** Draft

---

## Problem Statement

<2–4 sentences: what's broken or missing today for which persona, and what capability
this feature unlocks. Explain the "why" — not the "how".>

## User Stories

- As a <role>, I can <action> so that <benefit>.
- ...

## Acceptance Criteria

Label every AC — they become test targets in the plan and inputs to test-plan-agent.

**Happy paths:**
- AC-01: Given <precondition>, When <action>, Then <observable outcome>.
- AC-02: ...

**Error and edge cases:**
- AC-NN: Given <invalid state / missing input>, When <action>, Then <exact system response>.
- ...

**Audit / side effects:**
- AC-NN: Given any state change, Then an AuditLog entry is created with actor + timestamp + action.

## Data Requirements

What entities and fields this feature reads or writes. Reference design doc §4 —
do NOT re-define the full model.

**Reads from:** `Entity.field` — purpose  
**Writes to:** `Entity.field` — what gets set and when  
**New fields or enum values (if any):** `Entity.new_field: type` — reason  

## API Requirements

Reference design doc §6. List only the endpoints needed for this slice.

| Method | Path | Role | Purpose |
|---|---|---|---|
| ... | ... | ... | ... |

## UI Requirements

Reference design doc §9. List screens and key interactions.

- **Screen:** `<Name>` — what changes or is new
- **Interaction:** <action> → <result>
- **States:** loading / error / empty / content

## Business Rules & Validations

Explicit rules not derivable from the data model alone:

- BR-01: <rule>
- ...

## Out of Scope

- <Explicitly excluded>
- ...

## Open Questions

- OQ-01: <question> — *Assumed: <fallback for plan purposes>*
- ...
```
