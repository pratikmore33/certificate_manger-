# Plan 06 — Enhanced Analytics & Interactive Dashboards

## No model changes. No `rm backend/app.db` needed.

## Build order

```
schemas.py → crud.py → main.py → client.js
  → AdminDashboard (tabs + 4 sub-components)
  → ManagerDashboard (analytics) + ManagerQueue (request center)
  → EmployeeDashboard (personal KPI banner)
  → tests
```

---

## 1. `schemas.py`

### New classes

```python
class UserROIRow(BaseModel):
    user_id: int
    name: str
    email: str
    job_role: Optional[str] = None
    department: Optional[str] = None
    total_requests: int
    approved_count: int
    rejected_count: int
    completed_count: int
    total_invested: float
    total_reimbursed: float
    completion_rate: float      # completed / approved; 0.0 if approved == 0
    roi_score: float            # completed / total_requests; 0.0 if total == 0

class MonthlyTrendRow(BaseModel):
    month: str                  # "YYYY-MM"
    submitted_count: int
    approved_count: int
    rejected_count: int
    completed_count: int
    total_estimated_spend: float
    total_reimbursed: float

class MemberSummary(BaseModel):
    user_id: int
    name: str
    job_role: Optional[str] = None
    request_count: int
    completed_count: int
    total_invested: float
    total_reimbursed: float

class ManagerTeamAnalytics(BaseModel):
    team_size: int
    total_requests: int
    pending: int
    approved: int
    rejected: int
    completed: int
    total_invested: float
    total_reimbursed: float
    wasted_spend: float
    approval_rate: float
    completion_rate: float
    members: list[MemberSummary]

class UserPersonalAnalytics(BaseModel):
    total_requests: int
    pending: int
    approved: int
    rejected: int
    completed: int
    total_invested: float
    total_reimbursed: float
    completion_rate: float
    roi_score: float
```

### Updated class

`TeamAnalyticsRow` — add 3 fields:
```python
    wasted_spend: float
    approval_rate: float
    completion_rate: float
```

---

## 2. `crud.py` — 4 new helpers + update `get_team_analytics`

### `get_user_roi(db) → list[dict]`
- Query `User` where `app_role == "EMPLOYEE"`
- For each user: load their requests + REIMBURSED claims via `get_requests_by_employee` + reimbursement join
- Compute metrics in Python
- Sort by `total_invested` desc

### `get_monthly_trends(db) → list[dict]`
- Build list of 12 (year, month) tuples going back from today
- Query all requests + REIMBURSED claims
- Bucket by `submitted_at` month
- Zero-fill missing months
- Return sorted oldest → newest

Month arithmetic (no external dep):
```python
from datetime import datetime
now = datetime.utcnow()
months = []
y, m = now.year, now.month
for _ in range(12):
    months.append((y, m))
    m -= 1
    if m == 0: m = 12; y -= 1
months.reverse()   # oldest first
```

### `get_manager_team_analytics(db, manager_id) → dict`
- Load team members: `User` where `manager_id == manager_id` and `app_role == "EMPLOYEE"`
- Load all their requests
- Aggregate counts, spend, wasted
- Build `members` list per employee
- Return dict matching `ManagerTeamAnalytics`

### `get_user_personal_analytics(db, user_id) → dict`
- Load user's requests
- Load REIMBURSED claims for that user
- Compute all fields
- Return dict matching `UserPersonalAnalytics`

### `get_team_analytics` update
Add to each row dict:
```python
a["wasted_spend"] = sum(r.exam_cost_estimate for r in role_requests if r.status == "REJECTED")
decided = a["approved"] + a["rejected"]
a["approval_rate"] = round(a["approved"] / decided, 4) if decided > 0 else 0.0
a["completion_rate"] = round(a["completed"] / a["approved"], 4) if a["approved"] > 0 else 0.0
```

---

## 3. `main.py` — 4 new routes + updated imports

```python
GET /api/admin/analytics/users   → list[UserROIRow]        (require_role("ADMIN"))
GET /api/admin/analytics/trends  → list[MonthlyTrendRow]   (require_role("ADMIN"))
GET /api/manager/analytics       → ManagerTeamAnalytics    (require_role("MANAGER"))
GET /api/users/me/analytics      → UserPersonalAnalytics   (require_role("EMPLOYEE"))
```

---

## 4. `client.js` — 4 new exports

```js
export const getUserAnalytics      = () => fetchJSON('/api/admin/analytics/users')
export const getTrendAnalytics     = () => fetchJSON('/api/admin/analytics/trends')
export const getManagerAnalytics   = () => fetchJSON('/api/manager/analytics')
export const getMyAnalytics        = () => fetchJSON('/api/users/me/analytics')
```

---

## 5. New frontend components

### `src/components/admin/StatusDonut.jsx`
Props: `{ pending, approved, rejected }`
- 160×160 circle via `conic-gradient` on a `div` with `border-radius:50%`
- Color: PENDING=orange, APPROVED=green, REJECTED=red
- Centered label: total count
- Legend row below

### `src/components/admin/TrendChart.jsx`
Props: `{ rows }` (12 MonthlyTrendRow)
- Flex row of 12 vertical bars
- Bar height proportional to `submitted_count` (max = 100% of chart height 120px)
- Stacked: full bar = submitted (grey bg), inner bar = approved (green), tiny inner = completed (teal)
- Month label below (Jan, Feb …)
- Hover tooltip div (absolute positioned)

### `src/components/admin/SpendBars.jsx`
Props: `{ rows }` (TeamAnalyticsRow[])
- For each role: 3 horizontal bars (invested/blue, reimbursed/green, wasted/red)
- Width = amount / maxAmount * 100%
- ₹ label at end; role label on left (fixed width)

### `src/components/admin/RatesBars.jsx`
Props: `{ rows }` (TeamAnalyticsRow[])
- For each role: 2 horizontal bars (approval_rate/blue, completion_rate/green)
- Width = rate * 100%; % label inline

### `src/components/admin/MemberSpendBars.jsx`
Props: `{ members }` (MemberSummary[])
- For each member: 2 horizontal bars (total_invested/blue, total_reimbursed/green)
- Used in ManagerQueue analytics panel

---

## 6. `AdminDashboard.jsx` — full rewrite (tabbed)

```jsx
const TABS = ['Overview', 'Transactions', 'Users', 'Roles']
// State: activeTab, summary, skills, teams, allRequests, userROI, trends
// All fetched on mount in Promise.all([7 calls])

// Overview tab:
//   KPI cards (6) + spend row (unchanged) + StatusDonut + TrendChart

// Transactions tab:
//   filterStatus state, filterRole state
//   Table rows = allRequests filtered client-side
//   Columns: #, Employee, Role, Cert, Provider, Status badge, Completion badge, ₹Cost, ₹Reimbursed, Date

// Users tab:
//   sortKey state, sortDir state ('asc'|'desc')
//   Table with clickable headers → re-sort client-side
//   Columns: Employee, Role, Dept, Requests, Approved, Completed, Invested, Reimbursed, Completion%
//   Completion% = mini bar (width = completion_rate*100%) + text label

// Roles tab:
//   SpendBars (teams data)
//   RatesBars (teams data)
```

---

## 7. `ManagerQueue.jsx` — team request center

```jsx
// Keep all team requests and decision controls in this page.
// Default filter is ALL so it acts as a complete request center.
// Manager analytics live on the separate ManagerDashboard page.
```

---

## 8. `EmployeeDashboard.jsx` — add personal analytics banner

```jsx
// Fetch getMyAnalytics() in parallel with existing calls
// Render above existing content:
//   5 KPI pills: Requests / Approved / Completed / Invested / Reimbursed
//   Completion rate badge (color: green ≥ 0.7, yellow ≥ 0.4, red < 0.4)
//   StatusDonut (reuse with personal counts: pending/approved/rejected)
```

---

## 9. Tests — `tests/backend/test_enhanced_analytics.py`

| Test | What it checks |
|---|---|
| `test_user_roi_ok` | 200, list, all required fields present |
| `test_user_roi_forbidden_employee` | 403 |
| `test_user_roi_sorted_by_invested_desc` | first.total_invested ≥ last.total_invested |
| `test_user_roi_completion_rate_in_range` | all completion_rates ∈ [0.0, 1.0] |
| `test_trends_ok` | 200, exactly 12 rows |
| `test_trends_oldest_first` | rows[0].month < rows[-1].month |
| `test_trends_no_gaps` | consecutive months, no skips |
| `test_teams_has_new_fields` | wasted_spend, approval_rate, completion_rate present |
| `test_teams_approval_rate_range` | ∈ [0.0, 1.0] |
| `test_manager_analytics_ok` | 200, fields present, members list |
| `test_manager_analytics_forbidden_employee` | 403 |
| `test_manager_analytics_forbidden_admin` | 403 |
| `test_user_personal_analytics_ok` | 200, correct field set |
| `test_user_personal_analytics_no_auth` | 401 |

---

## 10. `ManagerDashboard.jsx` — dedicated user-wise analytics page

Add `/manager/dashboard` as the manager's default page:
- Full-page team analytics using `getManagerAnalytics()`
- Top: 3 spend cards (Invested / Reimbursed / Wasted) + Approval Rate + Completion Rate pills
- Middle: MemberSpendBars — per-employee horizontal spend chart
- Bottom: per-member detail table (name, role, requests, completed, invested, reimbursed, completion%)

Keep `/manager/budget` as a redirect to `/manager/dashboard` for compatibility. Navbar labels are `Dashboard` and `Request Center`.

---

## Files Touched

```
backend/app/schemas.py                            +5 new, update TeamAnalyticsRow
backend/app/crud.py                               +4 new helpers, update get_team_analytics
backend/app/main.py                               +4 routes, updated imports
frontend/src/api/client.js                        +4 exports
frontend/src/pages/AdminDashboard.jsx             full rewrite (tabbed, 7 API calls)
frontend/src/pages/EmployeeDashboard.jsx          add personal analytics banner
frontend/src/pages/ManagerQueue.jsx               all-requests team request center
frontend/src/pages/ManagerDashboard.jsx           new — full user-wise team analytics page
frontend/src/components/admin/StatusDonut.jsx     new
frontend/src/components/admin/TrendChart.jsx      new
frontend/src/components/admin/SpendBars.jsx       new
frontend/src/components/admin/RatesBars.jsx       new
frontend/src/components/admin/MemberSpendBars.jsx new
tests/backend/test_enhanced_analytics.py          new, ~14 tests
.claude/specs/06-enhanced-analytics.md
.claude/plans/06-enhanced-analytics.md
```

---

## Assumptions

- Month arithmetic uses stdlib `datetime` only (no `dateutil` needed).
- Trends bucket by `submitted_at` month (cohort = submission month, not decision month).
- `wasted_spend` = sum of `exam_cost_estimate` for REJECTED (not claimed_amount, since no claim is submitted for rejected requests).
- Employee personal analytics counts REIMBURSED claimed amounts (not estimated amounts) for `total_reimbursed`.
- Manager analytics panel loads lazily on first toggle (not on page load) to keep initial load fast.
