# Plan 05 — Admin Analytics Dashboard

## Layer order

`schemas.py` → `crud.py` → `main.py` → `client.js` → `AdminDashboard.jsx` → tests

## Backend

### schemas.py — 3 new classes

```python
class AnalyticsSummaryResponse(BaseModel):
    total_requests: int
    pending: int
    approved: int
    rejected: int
    completed: int
    reimbursed: int
    approval_rate: float          # approved / (approved + rejected); 0.0 if none decided
    total_estimated_spend: float  # sum exam_cost_estimate for APPROVED
    total_reimbursed: float       # sum claimed_amount for REIMBURSED claims
    wasted_spend: float           # sum exam_cost_estimate for REJECTED

class SkillCoverageRow(BaseModel):
    skill_tag: str
    request_count: int
    approved_count: int
    completed_count: int

class TeamAnalyticsRow(BaseModel):
    job_role: str
    employee_count: int           # distinct employee_ids
    total_requests: int
    pending: int
    approved: int
    rejected: int
    completed: int
    total_estimated_spend: float  # APPROVED only
    total_reimbursed: float       # REIMBURSED claims for this role
```

### crud.py — 4 new helpers

- `get_all_requests(db)` — query all CertificationRequest, order by submitted_at desc
- `get_analytics_summary(db)` — aggregate counts + sums, return dict
- `get_skill_coverage(db)` — filter skill_tag IS NOT NULL, group in-Python, sort by request_count desc
- `get_team_analytics(db)` — join CertificationRequest + User (employee), group by job_role in-Python

### main.py — 4 new routes (all ADMIN only, no model changes)

```
GET /api/admin/requests               → list[RequestDetailResponse]
GET /api/admin/analytics/summary      → AnalyticsSummaryResponse
GET /api/admin/analytics/skills       → list[SkillCoverageRow]
GET /api/admin/analytics/teams        → list[TeamAnalyticsRow]
```

No DB model changes — no need to delete app.db.

## Contract

| Method | Path | Auth | Response | Status |
|---|---|---|---|---|
| GET | `/api/admin/requests` | ADMIN | `list[RequestDetailResponse]` | 200 |
| GET | `/api/admin/analytics/summary` | ADMIN | `AnalyticsSummaryResponse` | 200 |
| GET | `/api/admin/analytics/skills` | ADMIN | `list[SkillCoverageRow]` | 200 |
| GET | `/api/admin/analytics/teams` | ADMIN | `list[TeamAnalyticsRow]` | 200 |

Non-ADMIN → 403.

## Frontend

### client.js — 4 new exports

```js
export const getAllRequests = () => fetchJSON('/api/admin/requests')
export const getAnalyticsSummary = () => fetchJSON('/api/admin/analytics/summary')
export const getSkillAnalytics = () => fetchJSON('/api/admin/analytics/skills')
export const getTeamAnalytics = () => fetchJSON('/api/admin/analytics/teams')
```

### AdminDashboard.jsx — full implementation

Three sections loaded in parallel via `Promise.all`:
1. **KPI row** — 6 stat cards (Total, Pending, Approved, Rejected, Completed, Reimbursed) + spend row (Estimated / Reimbursed / Wasted) + approval_rate pill
2. **Team Analytics table** — job_role, employees, requests, approved, completed, spend, reimbursed
3. **Skill Coverage bars** — plain CSS bars for each skill_tag, bars represent request_count

## Tests

File: `tests/backend/test_admin_analytics.py`

- Admin can GET /api/admin/requests (200, list)
- Employee cannot GET /api/admin/requests (403)
- Manager cannot GET /api/admin/requests (403)
- summary returns correct field set
- summary approval_rate is 0 when no decided requests (edge case using fresh data)
- skills returns rows sorted by request_count desc
- skills excludes requests with null skill_tag
- teams returns rows per job_role
- teams employee_count is distinct employees
- unauthenticated → 401 on admin routes

## Files Touched

```
backend/app/schemas.py         + 3 schemas
backend/app/crud.py            + 4 helpers
backend/app/main.py            + 4 routes + imports
frontend/src/api/client.js     + 4 exports
frontend/src/pages/AdminDashboard.jsx   full rewrite
tests/backend/test_admin_analytics.py  new, ~10 tests
.claude/specs/05-admin-analytics.md
.claude/plans/05-admin-analytics.md
```
