---
name: run-test-pipeline
description: >-
  Orchestrates the three-agent test pipeline (test-plan-agent → test-case-agent
  → review-agent) for a named feature module. Loops test-case + review until the
  Review Agent returns PROCEED (zero blocking findings) or 5 iterations are
  exhausted. Use whenever the user says "run the test pipeline for <module>" or
  "run test agents for <module>".
---

# Run Test Pipeline

This skill wires together the three custom agents defined in `.claude/agents/`
into a single, looping pipeline for a named feature module.

## What it does

1. **Plan** — runs `test-plan-agent` to produce `outputs/test_plan.md`
2. **Test Cases** — runs `test-case-agent` to produce `outputs/test_cases.md`
3. **Review** — runs `review-agent` to produce `outputs/review_report.md`
4. **Loop** — if the review is not PROCEED, runs test-case-agent again (incorporating the review findings), then re-runs review-agent. Repeats until PROCEED or 5 iterations.

## Directory contract

All input files are read directly from `.claude/` — no copying needed. Only the
`outputs/` directory is created at runtime.

| Path | Purpose |
|------|---------|
| `.claude/specs/<module>.md` | Feature spec — read directly |
| `.claude/plans/<module>.md` | Technical plan — read directly |
| `.claude/skills/*/SKILL.md` | Skill references — read directly |
| `.claude/agents/*/AGENT.md` | Agent instructions — read directly |
| `outputs/` | Created automatically; agents write here |

## How to invoke

When triggered, do the following steps **in order**:

### Step 0 — Identify the module

Extract the module name from the user's message (e.g. "user-module", "user module",
"1-user-module"). Normalise to kebab-case to match the filenames in `.claude/specs/`
and `.claude/plans/`.

### Step 1 — Verify inputs and create outputs directory

Run:

```bash
mkdir -p outputs
```

If `.claude/specs/<module>.md` or `.claude/plans/<module>.md` does not exist,
stop and tell the user which file is missing — do not proceed.

### Step 2 — Run Test Plan Agent

Spawn an agent with `agentType: claude` using the prompt:

> You are the Test Plan Agent. Your full instructions are in
> `.claude/agents/test-plan-agent/AGENT.md` — read that file first and follow
> every rule in it exactly.
>
> File locations for this run:
> - SPEC: `.claude/specs/<module>.md`
> - PLAN: `.claude/plans/<module>.md`
> - Write output to: `outputs/test_plan.md`
>
> End your output file with the exact sentinel line defined in AGENT.md.

Wait for this agent to complete before proceeding.

### Step 3 — Loop: Test Case Agent → Review Agent

Run the following loop (max 5 iterations):

**Test Case Agent prompt** (iteration 1):

> You are the Test Case Agent. Your full instructions are in
> `.claude/agents/test-case-agent/AGENT.md` — read that file first and follow
> every rule in it exactly.
>
> File locations for this run:
> - SPEC: `.claude/specs/<module>.md`
> - Test plan: `outputs/test_plan.md`
> - Skill references: `.claude/skills/*/SKILL.md` (read all files matching this glob)
> - Write output to: `outputs/test_cases.md`
>
> End your output file with the exact sentinel line defined in AGENT.md.

**Test Case Agent prompt** (iteration 2+):

> You are the Test Case Agent. Your full instructions are in
> `.claude/agents/test-case-agent/AGENT.md` — read that file first and follow
> every rule in it exactly.
>
> This is iteration N. The previous review found gaps — read
> `outputs/review_report.md` and address every item in the "Must fix" and
> "Should fix" sections before rewriting `outputs/test_cases.md`.
>
> File locations for this run:
> - SPEC: `.claude/specs/<module>.md`
> - Test plan: `outputs/test_plan.md`
> - Previous review: `outputs/review_report.md`
> - Skill references: `.claude/skills/*/SKILL.md` (read all files matching this glob)
> - Write output to: `outputs/test_cases.md` (overwrite)
>
> End your output file with the exact sentinel line defined in AGENT.md.

**Review Agent prompt** (every iteration):

> You are the Review Agent. Your full instructions are in
> `.claude/agents/review-agent/AGENT.md` — read that file first and follow
> every rule in it exactly.
>
> File locations for this run:
> - SPEC: `.claude/specs/<module>.md`
> - Test plan: `outputs/test_plan.md`
> - Test cases: `outputs/test_cases.md`
> - Skill references: `.claude/skills/*/SKILL.md` (read all files matching this glob)
> - Write output to: `outputs/review_report.md` (overwrite)
>
> After writing the file, output one line in exactly this format:
> `PIPELINE_STATUS: PROCEED` — if overall score ≥ 80, no dimension < 60, zero BLOCKERs
> `PIPELINE_STATUS: PROCEED WITH CAUTION` — if overall ≥ 60, no BLOCKER
> `PIPELINE_STATUS: BLOCK` — otherwise

**Loop exit condition:**
- Exit if Review Agent outputs `PIPELINE_STATUS: PROCEED`
- Exit if 5 iterations completed (report the final status to the user)

### Step 4 — Report to user

When the loop exits, report:

```
Test pipeline complete for <module>.

Iterations: N
Final status: <PROCEED | PROCEED WITH CAUTION | BLOCK>

Output files:
- outputs/test_plan.md
- outputs/test_cases.md
- outputs/review_report.md
```

If status is not PROCEED, tell the user which review dimensions are still failing
and suggest next steps.
