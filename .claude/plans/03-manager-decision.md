# Plan 03 — Manager Decision Queue
**Spec:** 03-manager-decision.md  
**Status:** Approved

---

## Layer Order

schemas → crud → routes → api client → pages/components

---

## 1. Schemas (`backend/app/schemas.py`)

Add:

```python
class AuditLogResponse(BaseModel):
    id: int
    request_id: int
    actor_id: Optional[int]
    action: str
    old_status: Optional[str]
    new_status: Optional[str]
    comment: Optional[str]
    created_at: datetime
    model_config = {"from_attributes": True}

class RequestDetailResponse(RequestResponse):
    employee: UserResponse
    audit_logs: list[AuditLogResponse]
    # reimbursement added in feature 04

class DecisionUpdate(BaseModel):
    status: str   # "APPROVED" or "REJECTED"
    decision_comment: str

    @field_validator('decision_comment')
    @classmethod
    def comment_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('decision_comment is required')
        return v.strip()

    @field_validator('status')
    @classmethod
    def valid_status(cls, v):
        if v not in ('APPROVED', 'REJECTED'):
            raise ValueError('status must be APPROVED or REJECTED')
        return v

class EmployeeContextResponse(BaseModel):
    employee: UserResponse
    requests: list[RequestResponse]
    total_estimated_spend: float
    total_reimbursed: float
    completed_count: int
    approved_count: int
    rejected_count: int
```

---

## 2. CRUD helpers (`backend/app/crud.py`)

```python
def get_requests_by_team(db, manager_id: int) -> list[CertificationRequest]
    # Joins User; filters User.manager_id == manager_id
    # Orders by submitted_at desc

def decide_request(db, req: CertificationRequest, data: DecisionUpdate, manager_id: int) -> CertificationRequest
    # Sets status, decided_at=utcnow, decided_by=manager_id, decision_comment
    # Appends AuditLog(action=APPROVED or REJECTED)

def get_employee_context(db, employee_id: int) -> dict
    # Returns all requests for employee + aggregates

def get_requests_for_user(db, user_id, app_role, request_id) -> CertificationRequest | None
    # Used by GET /api/requests/:id — returns request if:
    #   EMPLOYEE and req.employee_id == user_id
    #   MANAGER and employee's manager_id == user_id
    #   ADMIN (any)
    # Returns None if not found, raises 403 if found but unauthorized
```

---

## 3. Routes (`backend/app/main.py`)

```
GET  /api/requests/team               → require_role(MANAGER)   → get_requests_by_team → 200
GET  /api/requests/{id}               → get_current_user        → access check → 200 / 404 / 403
PATCH /api/requests/{id}/decision     → require_role(MANAGER)   → 409 if already decided → decide_request → 200
GET  /api/requests/{id}/employee-context → require_role(MANAGER) → get_employee_context → 200
```

**Access logic for `GET /api/requests/{id}`:**
1. Fetch request → 404 if missing
2. If EMPLOYEE: req.employee_id must == current_user.id → 403 otherwise
3. If MANAGER: employee's manager_id must == current_user.id → 403 otherwise
4. If ADMIN: always allowed

**Decision check in route:**
- If req.status != "PENDING" → 409 "This request has already been decided."

---

## 4. Frontend API client (`frontend/src/api/client.js`)

```js
export const getTeamRequests = () => fetchJSON('/api/requests/team')
export const getRequestDetail = (id) => fetchJSON(`/api/requests/${id}`)
export const decideRequest = (id, body) => jsonRequest('PATCH', `/api/requests/${id}/decision`, body)
export const getEmployeeContext = (id) => fetchJSON(`/api/requests/${id}/employee-context`)
```

---

## 5. Pages / Components

### `frontend/src/pages/ManagerQueue.jsx`
Replace placeholder with:
- Calls `getTeamRequests()` on mount
- Shows `loading → error → empty → list`
- Renders a `DecisionCard` for each request
- Filters to PENDING by default (show all via toggle later)

### `frontend/src/components/DecisionCard.jsx`
- Shows cert_name, provider, employee name, justification, cost, target date, skill tag
- Expandable: click "View Context" → calls `getEmployeeContext(request.id)` → shows `EmployeeContextPanel`
- Approve / Reject buttons toggle a comment textarea
- Submit → `decideRequest()` → `onRefresh()`
- Inline error display

### `frontend/src/components/EmployeeContextPanel.jsx`
- Employee name, role, department
- Stats: total spend, completed count, approved count, rejected count
- Recent requests list (compact)

### `frontend/src/components/AuditTimeline.jsx`
- Used inside request detail: ordered list of audit log entries
- Shows action badge, actor (or "System"), comment, timestamp

---

## 6. AC → Test Targets

| AC | What to verify |
|----|----------------|
| AC-01 | GET /api/requests/team returns team's requests with employee field |
| AC-02 | PATCH decision APPROVED → 200, status=APPROVED, decided_at set |
| AC-03 | PATCH decision REJECTED → 200, status=REJECTED |
| AC-04 | PATCH decision on already-decided → 409 |
| AC-05 | PATCH decision with empty comment → 422 |
| AC-06 | GET /api/requests/:id by owner → 200 |
| AC-07 | GET /api/requests/:id by manager of that employee → 200 |
| AC-08 | GET /api/requests/:id by ADMIN → 200 |
| AC-09 | GET /api/requests/:id by unrelated EMPLOYEE → 403 |
| AC-10 | GET /api/requests/:id/employee-context → EmployeeContextResponse shape |
| AC-11 | ManagerQueue renders, decision form, refresh on submit |
| AC-12 | After decision, audit_logs contain new entry |

---

## Files Touched

- `backend/app/schemas.py` — AuditLogResponse, RequestDetailResponse, DecisionUpdate, EmployeeContextResponse
- `backend/app/crud.py` — 3 new helpers
- `backend/app/main.py` — 4 new routes
- `frontend/src/api/client.js` — 4 new functions
- `frontend/src/pages/ManagerQueue.jsx` — full implementation
- `frontend/src/components/DecisionCard.jsx` — new file
- `frontend/src/components/EmployeeContextPanel.jsx` — new file
- `frontend/src/components/AuditTimeline.jsx` — new file
- `tests/backend/test_manager_decision.py` — new test file
