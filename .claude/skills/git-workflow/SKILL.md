---
name: git-workflow
description: >-
  Branch-per-feature git workflow for the Certification Platform. Use whenever
  starting a new feature, finishing one, or managing the full lifecycle:
  create branch → implement → test → review → PR → merge → cleanup → next
  feature. Enforces that main is always clean and every feature goes through
  the full SDLC pipeline before merging.
---

# Git Workflow — Branch per Feature

Every feature lives on its own branch. `main` is always in a working, demo-ready
state. Nothing lands on `main` without passing tests and a code review.

## The lifecycle (do these in order, every time)

```
main
 └── feature/NN-feature-name
       1. Spec       (/spec-writer)
       2. Plan       (/plan-writer NN-feature-name)
       3. Implement  (fastapi-backend + react-frontend skills)
       4. Tests      (/test-writter NN-feature-name)
       5. Test run   (/test-runner)
       6. Review     (/code-review-feature NN-feature-name)
       7. PR + merge (gh pr create → merge)
       8. Cleanup    (delete branch local + remote)
```

---

## Phase 1 — Start a feature (create branch)

Always branch from the latest `main`:

```bash
git checkout main
git pull origin main                              # sync first — never branch from stale main
git checkout -b feature/NN-feature-name           # e.g. feature/01-auth
```

Naming convention: `feature/<NN>-<kebab-case-name>` where `NN` matches the spec number.

Then run the spec + plan pipeline:
```
/spec-writer                   → .claude/specs/NN-feature-name.md
/plan-writer NN-feature-name   → .claude/plans/NN-feature-name.md
```

---

## Phase 2 — Implement

Follow the plan's numbered implementation steps. Use the layer skills:
- `fastapi-backend` for backend changes
- `react-frontend` for frontend changes
- `api-contracts` when touching anything both sides share

Commit frequently — one logical change per commit:

```bash
git add backend/app/models.py backend/app/schemas.py
git commit -m "feat(NN-feature-name): add <Thing> model and schemas"

git add backend/app/crud.py backend/app/main.py
git commit -m "feat(NN-feature-name): add <Thing> CRUD and routes"

git add frontend/src/api/client.js frontend/src/pages/<Page>.jsx
git commit -m "feat(NN-feature-name): add <Thing> frontend"
```

Commit message prefix:
- `feat(NN-name):` new feature work
- `fix(NN-name):` bug fix during implementation
- `test(NN-name):` test files
- `chore:` seed data, config, .gitignore tweaks

---

## Phase 3 — Test

```bash
# Write tests
# (invoke test-writter agent or run-test-pipeline skill)

# Run backend tests
cd backend && source .venv/bin/activate && pytest tests/ -v

# Run frontend tests
cd frontend && npm test -- --run

# Run E2E tests
npx playwright test

# Commit tests
git add backend/tests/ frontend/src/ tests/e2e/
git commit -m "test(NN-feature-name): add unit, component, and E2E tests"
```

All three layers must pass before opening a PR. If any fail, fix the code (or
tests if the assertion is wrong) and commit the fix.

---

## Phase 4 — Code review

```bash
# Ensure all changes are staged/committed first
git status    # should show "nothing to commit, working tree clean"

# Run code review skill
# /code-review-feature NN-feature-name
```

If the review returns CHANGES REQUESTED:
1. Fix the issues
2. Commit the fixes: `git commit -m "fix(NN-feature-name): address review findings"`
3. Re-run code review until APPROVED or APPROVED WITH SUGGESTIONS

---

## Phase 5 — Open PR

```bash
git push origin feature/NN-feature-name

gh pr create \
  --base main \
  --title "feat: NN-feature-name — <Feature Name>" \
  --body "$(cat <<'EOF'
## Summary
- <bullet: what this PR adds>
- <bullet: key design decisions>

## Spec
[.claude/specs/NN-feature-name.md](.claude/specs/NN-feature-name.md)

## Plan
[.claude/plans/NN-feature-name.md](.claude/plans/NN-feature-name.md)

## Test results
- Backend (pytest): N passed, 0 failed
- Frontend (Vitest): N passed, 0 failed
- E2E (Playwright): N passed, 0 failed

## Code review
Status: APPROVED / APPROVED WITH SUGGESTIONS

## Checklist
- [ ] All spec ACs satisfied
- [ ] All tests passing
- [ ] Code review passed
- [ ] `app.db` not committed
- [ ] No `.env` files committed
- [ ] No hardcoded secrets
EOF
)"
```

---

## Phase 6 — Merge

Once the PR is reviewed (self-review or peer):

```bash
# Merge via GitHub CLI (squash merge keeps main history clean)
gh pr merge --squash --delete-branch

# The --delete-branch flag deletes the remote branch automatically.
```

Then clean up locally:

```bash
git checkout main
git pull origin main                              # pull the merged squash commit
git branch -d feature/NN-feature-name            # delete local branch
```

Verify cleanup:
```bash
git branch                                        # should only show main
git branch -r                                     # should not show the feature branch
```

---

## Phase 7 — Start next feature

```bash
# Confirm main is clean and up to date
git status                                        # clean
git log --oneline -3                              # see the merged commit

# Start the next feature
git checkout -b feature/NN-next-feature-name
```

---

## Rules

- **Never commit directly to `main`** — always branch.
- **Never merge without tests passing** — all three layers (pytest, Vitest, Playwright).
- **Never commit `backend/app.db`** — it's in `.gitignore` and recreated on startup.
- **Never commit `.env` files** — `OPENAI_API_KEY` must never be in git history.
- **Never force-push to `main`** — if you need to rewrite history, ask first.
- **Delete branches after merge** — both locally (`git branch -d`) and remotely (`--delete-branch` on merge).
- **One feature per branch** — don't bundle unrelated changes.

## Quick reference

```bash
# Start
git checkout main && git pull origin main
git checkout -b feature/NN-name

# During work — commit often
git add <files> && git commit -m "feat(NN-name): <what>"

# Check status
git status
git log --oneline

# Push branch
git push origin feature/NN-name

# Open PR
gh pr create --base main --title "feat: NN-name" --body "..."

# Merge + delete remote
gh pr merge --squash --delete-branch

# Clean up local
git checkout main && git pull origin main
git branch -d feature/NN-name

# Verify
git branch && git branch -r
```
