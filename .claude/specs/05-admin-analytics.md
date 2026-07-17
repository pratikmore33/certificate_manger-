# Spec 05 — Admin Analytics Dashboard

**Status:** Approved  
**PRD ref:** HACK-CERT-01 § US-5, US-6, AC4

## Problem Statement

HR / Admin users have no way to answer org-level questions:
- What is our certification approval rate?
- How much have we spent vs. wasted on rejected requests?
- Which job roles have the most completed certifications?
- Which skill areas drive the most requests?

## User Stories

- **US-5 (Admin ROI):** As an Admin I can see total spend approved, total reimbursed, and wasted spend (rejected certs) in a single KPI row.
- **US-6 (Skill coverage):** As an Admin I can see which skill tags drive the most requests, approvals, and completions so I can identify high-demand areas.
- **US-7 (Team breakdown):** As an Admin I can see request volume, approval rate, and spend broken down by job role.
- **US-8 (All requests):** As an Admin I can read the full org-wide request list.

## Acceptance Criteria

- AC-01: `GET /api/admin/requests` returns all requests (any status) with employee + audit + reimbursement detail. ADMIN only.
- AC-02: `GET /api/admin/analytics/summary` returns KPI object with total_requests, pending, approved, rejected, completed, reimbursed count, approval_rate (0–1), total_estimated_spend (APPROVED), total_reimbursed (REIMBURSED claims), wasted_spend (REJECTED exam_cost_estimate sum).
- AC-03: `GET /api/admin/analytics/skills` returns rows sorted by request_count descending, only for requests with a non-null skill_tag. Each row: skill_tag, request_count, approved_count, completed_count.
- AC-04: `GET /api/admin/analytics/teams` returns one row per job_role, sorted by total_requests descending. Each row: job_role, employee_count (distinct), total_requests, pending, approved, rejected, completed, total_estimated_spend (APPROVED only), total_reimbursed (REIMBURSED claims).
- AC-05: All four endpoints return 403 for non-ADMIN users.
- AC-06: AdminDashboard displays summary KPI row, team table, and skill bar chart.

## Out of Scope

- CSV export
- Date-range filtering
- Budget allocation management
- Drill-down to individual request detail from admin view
