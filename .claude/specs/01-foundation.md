# SPEC: Foundation — Project Scaffold, Data Model, Seed Data & Auth
**Spec ID:** 01-foundation
**PRD Reference:** §3 Personas, §7 Data Model, §4.1 Core Workflow (Auth), §Appendix A Seed Data
**Priority:** P0
**Personas:** Employee, Manager, Admin
**Status:** Approved

---

## Problem Statement

Before any feature can be built, the system needs a working backend and frontend
scaffold, all database entities defined, realistic demo seed data loaded, and a
functioning login flow. Without this foundation every subsequent feature branch
has nothing to build on. This spec covers everything from project setup through
to "all 8 demo users can log in and land on a role-appropriate page."

## User Stories

- As any demo user, I can log in with my email and immediately land on a page
  suited to my role (Employee → dashboard, Manager → queue, Admin → admin panel).
- As a developer, I can `rm backend/app.db` and restart uvicorn to get a fully
  seeded database ready for demos in under 10 seconds.

## Acceptance Criteria

**Happy paths:**
- AC-01: Given I enter a valid demo email and click Login, Then I am authenticated and redirected to my role's home page.
- AC-02: Given I am authenticated, When I call GET /api/auth/me, Then I receive my full user record including app_role and job_role.
- AC-03: Given the backend starts with no app.db, Then all 9 tables are created and all seed data is present on first request.
- AC-04: Given I am an Employee, Then I land on `/dashboard`. Given I am a Manager, Then I land on `/manager/queue`. Given I am an Admin, Then I land on `/admin`.

**Error cases:**
- AC-05: Given I enter an unknown email, Then I see "User not found" and remain on the login page.
- AC-06: Given a request has no X-User-Id header, Then protected endpoints return 401.
- AC-07: Given a request has X-User-Id for an Employee on a manager-only endpoint, Then it returns 403.

## Data Requirements

All 9 entities from design doc §4.2 must exist:
`User`, `Skill`, `UserSkill`, `UserCertification`, `JobRoleCertificationSuggestion`,
`CertificationRequest`, `ReimbursementClaim`, `AIVerificationResult`, `AuditLog`, `TeamBudget`

Seed data (Appendix A): 8 users, skills per job_role, 10 cert suggestions, 6 requests
across all statuses, 2 reimbursement claims, 2 team budgets, audit log entries per
seeded request.

## API Requirements

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/api/auth/login` | None | Authenticate by email, return UserResponse |
| GET | `/api/auth/me` | Any | Return current user |

## UI Requirements

- **Screen: LoginPage** — email input + "Login" button + user picker (8 clickable demo user cards for speed)
- **Routing:** ProtectedLayout redirects to `/login` if not authenticated; role-based redirect from `/`
- **Nav:** Placeholder pages for `/dashboard`, `/manager/queue`, `/admin` with correct role labels

## Out of Scope

- Password hashing, JWT, real OAuth
- Any feature beyond login + role routing (those are features 02–05)

## Open Questions

- None — PRD and design doc fully specify this slice.
