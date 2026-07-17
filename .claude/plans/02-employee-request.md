# Plan 02 — Employee Certification Request
**Spec:** 02-employee-request.md  
**Status:** Approved

---

## Layer Order

models (done) → schemas → crud → routes → api client → components/pages

---

## 1. Schemas (`backend/app/schemas.py`)

Add to existing file:

```python
from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, field_validator

class RequestCreate(BaseModel):
    cert_name: str
    provider: str
    justification: str
    exam_cost_estimate: float
    target_date: date
    skill_tag: Optional[str] = None

    @field_validator('cert_name', 'provider')
    @classmethod
    def not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('must not be empty')
        return v.strip()

    @field_validator('justification')
    @classmethod
    def min_justification(cls, v):
        if len(v.strip()) < 10:
            raise ValueError('must be at least 10 characters')
        return v.strip()

    @field_validator('exam_cost_estimate')
    @classmethod
    def positive_cost(cls, v):
        if v <= 0:
            raise ValueError('must be greater than 0')
        return v

class RequestResponse(BaseModel):
    id: int
    employee_id: int
    cert_name: str
    provider: str
    justification: str
    exam_cost_estimate: float
    target_date: date
    skill_tag: Optional[str]
    status: str
    submitted_at: datetime
    decided_at: Optional[datetime]
    decided_by: Optional[int]
    decision_comment: Optional[str]
    completion_status: str
    result: Optional[str]
    score: Optional[float]
    actual_completion_date: Optional[date]
    expiry_date: Optional[date]
    model_config = {"from_attributes": True}

class ProgressUpdate(BaseModel):
    completion_status: str   # IN_PROGRESS or COMPLETED
    result: Optional[str] = None
    score: Optional[float] = None
    actual_completion_date: Optional[date] = None

class UserCertificationResponse(BaseModel):
    id: int
    cert_name: str
    provider: str
    obtained_date: date
    expiry_date: Optional[date]
    model_config = {"from_attributes": True}

class SuggestionResponse(BaseModel):
    id: int
    suggested_cert_name: str
    provider: str
    related_skill: Optional[str]
    priority: int
    already_held: bool
    model_config = {"from_attributes": True}
```

---

## 2. CRUD helpers (`backend/app/crud.py`)

```python
def create_request(db, employee_id: int, data: RequestCreate) -> CertificationRequest
    # Check duplicate: existing PENDING or APPROVED request with same cert_name (ilike)
    # If found → raise HTTPException(409, "An active request for this certification already exists.")
    # Create + return

def get_requests_by_employee(db, employee_id: int) -> list[CertificationRequest]

def get_request_by_id(db, request_id: int) -> Optional[CertificationRequest]

def update_progress(db, request: CertificationRequest, data: ProgressUpdate) -> CertificationRequest
    # Sets completion_status, result, score, actual_completion_date
    # Appends AuditLog(action=PROGRESS_UPDATED)

def get_user_certifications(db, user_id: int) -> list[UserCertification]

def get_suggested_certifications(db, job_role: str, user_id: int) -> list[dict]
    # Queries CertificationSuggestion for job_role
    # Checks UserCertification for user_id to set already_held
    # Returns list of SuggestionResponse-compatible dicts
```

---

## 3. Routes (`backend/app/main.py`)

New endpoints to add:

```
POST   /api/requests               → require_role(EMPLOYEE)    → create_request → 201
GET    /api/requests/me            → require_role(EMPLOYEE)    → get_requests_by_employee → 200
PATCH  /api/requests/{id}/progress → get_current_user          → ownership check + APPROVED check → update_progress → 200
GET    /api/users/me/certifications        → require_role(EMPLOYEE) → get_user_certifications
GET    /api/users/me/suggested-certifications → require_role(EMPLOYEE) → get_suggested_certifications
```

**Progress update checks (in route handler):**
1. Request must exist → 404 if not
2. `request.employee_id == current_user.id` → 403 if not (`"You can only update progress on your own requests."`)
3. `request.status == "APPROVED"` → 400 if not (`"Progress can only be updated on approved requests."`)

---

## 4. Frontend API client (`frontend/src/api/client.js`)

Add:
```js
export const createRequest = (body) => jsonRequest('POST', '/api/requests', body)
export const getMyRequests = () => fetchJSON('/api/requests/me')
export const updateProgress = (id, body) => jsonRequest('PATCH', `/api/requests/${id}/progress`, body)
export const getMyCertifications = () => fetchJSON('/api/users/me/certifications')
export const getSuggestedCertifications = () => fetchJSON('/api/users/me/suggested-certifications')
```

---

## 5. Pages / Components

### `frontend/src/pages/EmployeeDashboard.jsx`
Replace placeholder with:
- "New Request" button → toggles `NewRequestForm` inline
- Calls `getMyRequests()` on mount; refreshes after form submit
- Renders `RequestCard` for each request
- Shows suggested certs panel on the side (calls `getSuggestedCertifications()`)

### `frontend/src/components/NewRequestForm.jsx`
Form fields:
- `cert_name` (text, required)
- `provider` (text, required)
- `justification` (textarea, required, min 10 chars hint)
- `exam_cost_estimate` (number, required, >0)
- `target_date` (date, required)
- `skill_tag` (text, optional)
- Submit → `createRequest()` → on success call `onSuccess()` callback
- Shows inline error on 409 or validation failures

### `frontend/src/components/RequestCard.jsx`
Displays:
- `cert_name`, `provider`, status badge, completion_status badge, `submitted_at` (formatted)
- If `status=APPROVED` and `completion_status != COMPLETED`: show "Update Progress" dropdown (NOT_STARTED / IN_PROGRESS / COMPLETED) → calls `updateProgress()`

### `frontend/src/components/SuggestedCertPanel.jsx`
Small sidebar panel:
- Heading "Suggested for your role"
- Lists suggestions; `already_held=true` shown with a checkmark/muted style

---

## 6. Acceptance Criteria → Test Targets

| AC | What to hit |
|----|-------------|
| AC-01 | POST /api/requests with valid body → 201, appears in /me list |
| AC-02 | POST duplicate cert_name → 409 |
| AC-03 | GET /api/requests/me returns employee's requests |
| AC-04 | POST with empty cert_name / short justification / cost≤0 → 422 |
| AC-05 | GET /api/users/me/suggested-certifications → list with already_held |
| AC-06 | GET /api/users/me/certifications → UserCertification list |
| AC-07 | PATCH /api/requests/:id/progress IN_PROGRESS on approved → 200 |
| AC-08 | PATCH progress on PENDING → 400 |
| AC-09 | PATCH progress as different employee → 403 |
| AC-10 | Dashboard renders, New Request form opens, submit refreshes list |
| AC-11 | Manager hitting POST /api/requests → 403 |

---

## Files Touched

- `backend/app/schemas.py` — add RequestCreate, RequestResponse, ProgressUpdate, UserCertificationResponse, SuggestionResponse
- `backend/app/crud.py` — add 5 helpers
- `backend/app/main.py` — add 5 routes
- `frontend/src/api/client.js` — add 5 endpoint functions
- `frontend/src/pages/EmployeeDashboard.jsx` — full implementation
- `frontend/src/components/NewRequestForm.jsx` — new file
- `frontend/src/components/RequestCard.jsx` — new file
- `frontend/src/components/SuggestedCertPanel.jsx` — new file
