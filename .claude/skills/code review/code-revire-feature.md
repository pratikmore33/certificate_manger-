---
description: "Runs parallel security and quality code review for a specific Certification Platform feature. Pass the spec name as argument e.g. /code-review-feature 03-request-submission"
allowed-tools: Bash(git diff), Bash(git diff --staged)
---

Run the full code review pipeline for the feature specified in $ARGUMENTS.

If no argument is provided, stop immediately and say:
"Please provide a spec name. Usage: /code-review-feature <spec-name>
Example: /code-review-feature 01-auth"

## Pre-flight Check

Before invoking any subagents, collect the diff:
- Run `git diff` for unstaged changes
- Run `git diff --staged` for staged changes
- Combine both into a single diff

If both are empty, stop immediately and say:
"No changes detected. Implement the feature before running code review."

If `.claude/specs/$ARGUMENTS.md` does not exist, stop and say:
"Spec file not found at .claude/specs/$ARGUMENTS.md — check the spec name and try again."

---

## Step 1: Parallel Review

Invoke both subagents simultaneously with the same context:

**security-reviewer** receives:
- The combined diff from the pre-flight check
- Spec file for context: `.claude/specs/$ARGUMENTS.md`
- Design doc: `.claude/design/01-certification-platform-design.md`
- Instruction: Review only the changed code for security vulnerabilities relevant
  to this project: SQL injection via ORM misuse, missing role checks (`require_role`
  not applied), file upload issues (missing size cap, path traversal), insecure
  direct object reference (employee accessing another employee's data), hardcoded
  secrets, unvalidated redirect, AI output used without sanitization. Do not comment
  on quality or style.

**quality-reviewer** receives:
- The combined diff from the pre-flight check
- Spec file for context: `.claude/specs/$ARGUMENTS.md`
- Skill files: `.claude/skills/fastapi-backend/SKILL.md`, `.claude/skills/react-frontend/SKILL.md`, `.claude/skills/api-contracts/SKILL.md`
- Instruction: Review only the changed code for quality issues: CRUD helpers that
  contain HTTPException (violates layering), routes that skip 404/409 checks,
  partial update that doesn't use `exclude_unset`, AuditLog write missing on a
  state-changing route, frontend component that calls `fetch` directly instead of
  `client.js`, mutation handler that doesn't call `refresh()`, missing loading/error/
  empty states. Do not comment on security.

Both subagents must run in parallel.

---

## Step 2: Unified Report

Once both subagents complete, combine their findings:

```
Code Review Report — $ARGUMENTS
================================

Security Findings
-----------------
[security-reviewer output]

Quality Findings
----------------
[quality-reviewer output]

Combined Action Plan
--------------------
Ordered checklist — fix in this priority:
1. Critical security findings
2. Quality CHANGES REQUESTED (layering violations, missing audit log, etc.)
3. Medium/low security findings
4. Quality suggestions

Overall Verdict
---------------
APPROVED          — no issues found
APPROVED WITH SUGGESTIONS — minor issues, can commit and fix later
CHANGES REQUESTED — must fix before committing (see action plan)
```

---

## Step 3: Ask for Approval

After presenting the report, ask:
"Do you want me to implement the action plan fixes now?"

Wait for explicit confirmation before touching any files.

---

## Rules

- Do NOT edit any files before user approval
- Do NOT start one reviewer before the other — both must run in parallel
- Do NOT skip the pre-flight diff check
- Do NOT report APPROVED if there are CHANGES REQUESTED items
