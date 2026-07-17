# Spec 06 — Enhanced Analytics & Interactive Dashboards (Admin + Manager + User)

**Status:** Approved
**Builds on:** Features 01–05

---

## Problem Statement

Three different personas need richer, more visual analytical views that the current screens don't provide:

1. **Admin** — current dashboard is one scrolling page of tables with no drill-down, no trend chart, no role/department spend comparison, no per-user ROI view, and no transaction-level search.
2. **Manager** — the Request Center lists team requests, while a separate Dashboard is needed for team spend, completion rates, and per-employee progress.
3. **Employee** — the Dashboard page shows a list of requests but no personal KPI summary: no total invested, no completion rate, no portfolio ROI view.

---

## User Stories

### Admin (US-A through US-E)

**US-A (Transactions):** As an Admin I can search/filter every certification request in a table (by status and job role) with employee name, cost, outcome, and dates.

**US-B (User ROI):** As an Admin I can see a per-employee ROI table — invested, reimbursed, completion rate — sortable by any column, so I can identify high-value vs. stalled employees.

**US-C (Role/Dept Spend):** As an Admin I can compare spend, approval rate, wasted spend, and completion rate across all job roles via horizontal bar charts.

**US-D (Monthly Trends):** As an Admin I can see 12 monthly bars of request submissions and spend to spot ramp-ups or seasonal patterns.

**US-E (Tabs):** As an Admin the dashboard has tabs — Overview · Transactions · Users · Roles — so I can focus on one lens at a time.

### Manager (US-F through US-H)

**US-F (Team KPIs):** As a Manager I can see a KPI row for my team: total requests, pending, approved, completed, and team spend so far.

**US-G (Per-employee table):** As a Manager I can see a table of my direct reports with their request counts, completion rate, and spend, so I know who to follow up with.

**US-H (Visual spend bar):** As a Manager I can see a simple horizontal spend bar comparing each team member's invested vs. reimbursed amounts.

### Employee (US-I through US-K)

**US-I (Personal KPIs):** As an Employee I can see my personal summary: total requests, approved, completed, total invested, and total reimbursed at the top of my dashboard.

**US-J (Completion rate pill):** As an Employee I can see my personal completion rate (completed / approved) prominently so I know my track record.

**US-K (Spend donut):** As an Employee I can see a small status donut showing the proportion of my requests by status.

---

## Acceptance Criteria

### New Backend Endpoints

**AC-01 `GET /api/admin/analytics/users`** — ADMIN only; one row per EMPLOYEE with ≥ 1 request; fields: `user_id`, `name`, `email`, `job_role`, `department`, `total_requests`, `approved_count`, `rejected_count`, `completed_count`, `total_invested`, `total_reimbursed`, `completion_rate`, `roi_score`; sorted by `total_invested` desc.

**AC-02 `GET /api/admin/analytics/trends`** — ADMIN only; exactly 12 rows (last 12 calendar months incl. current), ordered oldest → newest; fields: `month` (YYYY-MM), `submitted_count`, `approved_count`, `rejected_count`, `completed_count`, `total_estimated_spend`, `total_reimbursed`; months with zero activity are zero-filled.

**AC-03 Enhanced `GET /api/admin/analytics/teams`** — adds `wasted_spend`, `approval_rate`, `completion_rate` to each row. Existing fields/ordering unchanged.

**AC-04 `GET /api/manager/analytics`** — MANAGER only; aggregates over the calling manager's team; returns single object: `team_size`, `total_requests`, `pending`, `approved`, `rejected`, `completed`, `total_invested`, `total_reimbursed`, `wasted_spend`, `approval_rate`, `completion_rate`, plus `members: [MemberSummary]` where each member has `user_id`, `name`, `job_role`, `request_count`, `completed_count`, `total_invested`, `total_reimbursed`.

**AC-05 `GET /api/users/me/analytics`** — any authenticated user; returns personal stats: `total_requests`, `pending`, `approved`, `rejected`, `completed`, `total_invested`, `total_reimbursed`, `completion_rate`, `roi_score`.

### Frontend

**AC-06 AdminDashboard** — 4 tabs (Overview · Transactions · Users · Roles), all data fetched in parallel on mount.
- Overview: existing KPIs + status donut (CSS conic-gradient) + 12-month trend bar chart
- Transactions: filterable table (status + job role dropdowns), row count badge
- Users: sortable table with mini inline completion progress bar per row
- Roles: horizontal spend bars + approval/completion rate bars

**AC-07 Manager experience** — `/manager/dashboard` shows team KPI and spend cards, a per-member spend chart, and a user-wise detail table. `/manager/queue` remains the Request Center, loads all team requests, and defaults to the ALL filter.

**AC-08 EmployeeDashboard** — add a personal analytics banner at the top: 5 KPI pills (Requests / Approved / Completed / Invested / Reimbursed) + completion rate pill + mini status donut.

### Auth

**AC-09** `GET /api/manager/analytics` returns 403 for EMPLOYEE and ADMIN.
**AC-10** `GET /api/users/me/analytics` returns 401 with no auth header.

---

## Out of Scope

- Date-range filtering
- CSV export
- Drill-down from admin transaction row to request detail page
- Real-time refresh
- Budget allocation editing
