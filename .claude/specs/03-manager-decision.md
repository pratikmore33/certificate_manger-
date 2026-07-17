# Spec 03 — Manager Decision Queue
**Status:** Approved  
**Branch:** feature/03-manager-decision

---

## Problem Statement

Managers need a queue to review pending certification requests from their team, approve or reject them with a comment, and view the full history of each employee's certifications. Employees and admins also need to view individual request details (status, decision, audit trail).

---

## User Stories

1. **As a MANAGER**, I can see all PENDING requests from my team so I can decide which to approve.
2. **As a MANAGER**, I can approve or reject a request with a required comment so the employee knows the rationale.
3. **As a MANAGER**, I can view the full detail of any request (status, employee info, audit log) to make an informed decision.
4. **As a MANAGER**, I can view an employee's certification history and spending context before deciding.
5. **As an EMPLOYEE**, I can view the detail of my own requests including the decision comment and audit trail.
6. **As an ADMIN**, I can view the detail of any request.

---

## Acceptance Criteria

**AC-01 — Team queue**  
`GET /api/requests/team` (MANAGER) returns all requests for employees whose `manager_id == current_user.id`, ordered by `submitted_at` desc. Each item is a `RequestDetailResponse` (includes `employee`, `audit_logs`, `reimbursement: null`).

**AC-02 — Approve/reject (happy path)**  
`PATCH /api/requests/:id/decision` with `{status: "APPROVED", decision_comment: "..."}` returns 200, updated `RequestResponse` with `status=APPROVED`, `decided_at` set, `decided_by=manager_id`.

**AC-03 — Reject (happy path)**  
Same endpoint with `{status: "REJECTED", decision_comment: "..."}` returns 200, `status=REJECTED`.

**AC-04 — Already decided → 409**  
Calling decision on a request already APPROVED or REJECTED returns 409 `"This request has already been decided."`.

**AC-05 — Missing comment → 422**  
`decision_comment` empty/missing → 422.

**AC-06 — Request detail (own employee)**  
`GET /api/requests/:id` by the owning EMPLOYEE returns 200 `RequestDetailResponse`.

**AC-07 — Request detail (manager's team)**  
`GET /api/requests/:id` by the MANAGER whose team includes the employee returns 200.

**AC-08 — Request detail (admin)**  
`GET /api/requests/:id` by an ADMIN returns 200.

**AC-09 — Request detail (unauthorized)**  
`GET /api/requests/:id` by an EMPLOYEE who does not own the request returns 403 `"You do not have access to this request."`.

**AC-10 — Employee context panel**  
`GET /api/requests/:id/employee-context` (MANAGER only) returns `EmployeeContextResponse`: employee info, all their requests, spend totals, counts.

**AC-11 — ManagerQueue page renders**  
`/manager/queue` shows PENDING requests. Each card has Approve/Reject buttons with a comment textarea. Submitting a decision removes the request from the queue (refresh).

**AC-12 — Decision audit log**  
After approve/reject, `GET /api/requests/:id` audit_logs includes an APPROVED or REJECTED entry with the manager's actor_id and comment.

---

## Out of Scope

- Team budget page (feature 03 only covers decisions, not budget meters)
- Reimbursement review (feature 04)
- Admin analytics (feature 05)

---

## Open Questions

None.
