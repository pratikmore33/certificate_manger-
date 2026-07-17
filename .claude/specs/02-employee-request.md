# Spec 02 — Employee Certification Request
**Status:** Approved  
**Branch:** feature/02-employee-request

---

## Problem Statement

Employees need to submit certification requests through a structured form and track all their submissions in a dashboard. Currently placeholders exist for `EmployeeDashboard`. This feature fills in the full employee-facing flow: view past requests, submit a new request, and optionally update progress on an approved request (NOT_STARTED → IN_PROGRESS → COMPLETED is covered here for the "mark progress" case; the reimbursement upload stays in feature 04).

---

## User Stories

1. **As an EMPLOYEE**, I can open my dashboard and see all my certification requests with their statuses.
2. **As an EMPLOYEE**, I can click "New Request" and submit a certification request form with cert name, provider, justification, cost estimate, target date, and optional skill tag.
3. **As an EMPLOYEE**, I can see suggested certifications for my job role on the dashboard to help me decide what to request.
4. **As an EMPLOYEE**, I can see my existing certifications so I know what I already hold.
5. **As an EMPLOYEE**, I can view detail on any of my requests (status, decision comment, audit log).
6. **As an EMPLOYEE with an APPROVED request**, I can update the progress status (NOT_STARTED → IN_PROGRESS → COMPLETED) so the manager can track my progress.

---

## Acceptance Criteria

**AC-01 — Submit request (happy path)**  
`POST /api/requests` with a valid body returns 201 and a `RequestResponse`. The new request appears in `GET /api/requests/me`.

**AC-02 — Duplicate detection**  
If the employee already has a PENDING or APPROVED request for the same `cert_name` (case-insensitive), `POST /api/requests` returns 409 with `"An active request for this certification already exists."`.

**AC-03 — List my requests**  
`GET /api/requests/me` returns all requests for the authenticated employee (may be empty). Each item includes `id, cert_name, provider, status, completion_status, submitted_at`.

**AC-04 — Request validation**  
Missing/empty `cert_name`, `provider`, or `justification` (<10 chars) → 422. `exam_cost_estimate` ≤ 0 → 422. Missing `target_date` → 422.

**AC-05 — Suggested certifications**  
`GET /api/users/me/suggested-certifications` returns suggestions matching the employee's `job_role`, including the `already_held` flag.

**AC-06 — Existing certifications**  
`GET /api/users/me/certifications` returns the employee's `UserCertification` records.

**AC-07 — Progress update (happy path)**  
`PATCH /api/requests/:id/progress` by the owning EMPLOYEE with `{completion_status: "IN_PROGRESS"}` returns 200 and the updated `RequestResponse`.

**AC-08 — Progress update requires APPROVED status**  
`PATCH /api/requests/:id/progress` on a PENDING request returns 400 `"Progress can only be updated on approved requests."`.

**AC-09 — Progress update authorization**  
`PATCH /api/requests/:id/progress` by a different EMPLOYEE returns 403 `"You can only update progress on your own requests."`.

**AC-10 — EmployeeDashboard renders**  
The `/dashboard` page loads, shows a "New Request" button, and renders the request list. Clicking "New Request" opens the submission form. Submitting a valid form adds the request to the list without a full page reload.

**AC-11 — ROLE guard**  
A MANAGER or ADMIN hitting `POST /api/requests` or `GET /api/requests/me` gets 403.

---

## Out of Scope

- Reimbursement upload (feature 04)
- Manager queue / decision endpoints (feature 03)
- `GET /api/requests/:id` detail page (feature 03; employees will share the detail view with manager)
- Admin analytics (feature 05)

---

## Open Questions

None — all decisions derivable from design doc and existing seed data.
