# PLAN: Foundation — Project Scaffold, Data Model, Seed Data & Auth
**Plan ID:** 01-foundation
**Spec:** [01-foundation](../specs/01-foundation.md)
**Design ref:** §2 Stack, §3 Structure, §4 Data Model, §5 Auth, §6.1 Auth API, §10 Seed Data
**Priority:** P0
**Status:** Approved

---

## Summary

Creates the entire project skeleton: backend (FastAPI + SQLAlchemy + SQLite) with
all 9 ORM models, comprehensive seed data, and auth endpoints; frontend (React 18 +
Vite) with AuthContext, react-router-dom routing, LoginPage, and placeholder pages
for each role. By the end, all 8 demo users can log in and land on a role page.

---

## Layer 1 — Database (`backend/app/models.py`)

All enums as `str, Enum` (stored as VARCHAR). All entities from design doc §4.2.

**Enums:** `AppRole`, `JobRole`, `Proficiency`, `RequestStatus`, `CompletionStatus`,
`ExamResult`, `ReimbursementStatus`, `AuditAction`, `AIRecommendation`

**Tables (9):**

| Model | Key columns | Constraints |
|---|---|---|
| User | id, name, email, app_role, job_role, manager_id, department | email UNIQUE |
| Skill | id, name, category | name UNIQUE |
| UserSkill | id, user_id, skill_id, proficiency | FK User, FK Skill |
| UserCertification | id, user_id, cert_name, provider, obtained_date, expiry_date | FK User |
| JobRoleCertificationSuggestion | id, job_role, suggested_cert_name, provider, related_skill, priority | |
| CertificationRequest | id, employee_id, cert_name, provider, justification, exam_cost_estimate, target_date, skill_tag, status(PENDING), submitted_at, decided_at, decided_by, decision_comment, completion_status(NOT_STARTED), result, score, actual_completion_date, expiry_date | FK User×2 |
| ReimbursementClaim | id, request_id, certificate_file_url, certificate_file_hash, claimed_amount, reimbursement_status(NOT_SUBMITTED), reviewed_by, reviewed_at, review_comment | request_id UNIQUE, FK CR, FK User |
| AIVerificationResult | id, reimbursement_claim_id, extracted_json, confidence_score, discrepancies, ai_recommendation, ai_reason_text, created_at | claim_id UNIQUE |
| AuditLog | id, request_id, actor_id, action, old_status, new_status, comment, created_at | FK CR, FK User nullable |
| TeamBudget | id, manager_id, period, allocated_amount, period_start, period_end | FK User |

---

## Layer 2 — Pydantic Schemas (`backend/app/schemas.py`)

Only User-related schemas needed for this feature:

```
LoginRequest:  email: EmailStr
UserResponse:  id, name, email, app_role, job_role, manager_id, department, created_at
               model_config = {"from_attributes": True}
```

---

## Layer 3 — CRUD (`backend/app/crud.py`)

```python
get_user_by_id(db, id) -> User | None
get_user_by_email(db, email) -> User | None
```

---

## Layer 4 — Auth + Routes (`backend/app/auth.py` + `backend/app/main.py`)

**auth.py:**
- `get_current_user(x_user_id: int = Header(...), db)` → fetches User by id, raises 401 if not found
- `require_role(*roles)` → returns a dependency that raises 403 if user's app_role not in roles

**main.py auth routes:**
```
POST /api/auth/login  — no auth — body: LoginRequest — success: 200 UserResponse — error: 404
GET  /api/auth/me     — any auth — success: 200 UserResponse
```

CORS: allow `http://localhost:5173`.

---

## Layer 5 — Seed Data (`backend/app/seed.py`)

Idempotent `seed_all(db)` called from lifespan. Skips each section if already seeded.

**Users (8):**
```
admin@demo.com   — ADMIN,    job_role=None,               dept=HR
rohan@demo.com   — MANAGER,  job_role=None,               dept=Engineering
neha@demo.com    — MANAGER,  job_role=None,               dept=Engineering
priya@demo.com   — EMPLOYEE, BACKEND_DEVELOPER,  manager=rohan
arjun@demo.com   — EMPLOYEE, DEVOPS_ENGINEER,   manager=rohan
sara@demo.com    — EMPLOYEE, AI_ML_ENGINEER,    manager=rohan
kunal@demo.com   — EMPLOYEE, FRONTEND_DEVELOPER,manager=neha
divya@demo.com   — EMPLOYEE, DATA_ENGINEER,     manager=neha
```

**Skills + UserSkills:** Per design doc Appendix A — 4–5 skills per job_role, seeded as Skill rows then linked via UserSkill (INTERMEDIATE proficiency).

**JobRoleCertificationSuggestions (10):** All 10 rows from Appendix A.

**UserCertifications (pre-existing, seeded):** 2–3 existing certs per employee (e.g. Priya holds AWS Cloud Practitioner, Arjun holds Docker Certified Associate).

**CertificationRequests (6):** One per required demo status:

| Employee | Cert | Status | CompletionStatus | Notes |
|---|---|---|---|---|
| priya | Oracle Java SE | PENDING | NOT_STARTED | Rohan's queue |
| arjun | CKA | APPROVED | NOT_STARTED | approved, not started |
| sara | AWS ML Specialty | APPROVED | IN_PROGRESS | in progress |
| kunal | Meta Frontend | APPROVED | COMPLETED | reimbursement PENDING_REVIEW |
| divya | Google Data Eng | APPROVED | COMPLETED | REIMBURSED |
| priya | Spring Cert | REJECTED | NOT_STARTED | rejected with comment |

**ReimbursementClaims (2):** For kunal (PENDING_REVIEW) and divya (REIMBURSED).

**AuditLog entries:** One per state transition in seeded requests (SUBMITTED, APPROVED/REJECTED, PROGRESS_UPDATED, COMPLETED, REIMBURSEMENT_SUBMITTED, REIMBURSEMENT_APPROVED).

**TeamBudgets (2):**
```
rohan — 2025-H1 — ₹150,000 — Jan 1 to Jun 30 2025
neha  — 2025-H1 — ₹120,000 — Jan 1 to Jun 30 2025
```

---

## Layer 6 — Frontend

**Scaffold:** `npm create vite@latest frontend -- --template react`
**Extra deps:** `npm install react-router-dom`

**`frontend/.env`:**
```
VITE_API_BASE_URL=http://localhost:8000
```

**`frontend/src/api/client.js`** — fetchJSON + auth routes:
```js
const BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

export async function fetchJSON(path, init = {}) { ... }

export const loginUser = (email) => fetchJSON('/api/auth/login', jsonRequest('POST', { email }))
export const getMe = () => fetchJSON('/api/auth/me')
```

**`frontend/src/context/AuthContext.jsx`** — stores user in localStorage, exposes `login(email)` / `logout()` / `user`.

**`frontend/src/pages/LoginPage.jsx`** — email input + "Login" button + 8 clickable demo user cards (click prefills email).

**`frontend/src/App.jsx`** — BrowserRouter + AuthProvider + Routes:
- `/login` → LoginPage
- `/` → DefaultRedirect (role-based)
- `/dashboard` → EmployeeDashboard placeholder (role-gated: EMPLOYEE)
- `/manager/queue` → ManagerQueue placeholder (role-gated: MANAGER)
- `/admin` → AdminDashboard placeholder (role-gated: ADMIN)

---

## Files Touched

**Backend (new):**
- `backend/requirements.txt`
- `backend/.env.example`
- `backend/app/__init__.py`
- `backend/app/config.py`
- `backend/app/database.py`
- `backend/app/models.py`
- `backend/app/schemas.py`
- `backend/app/crud.py`
- `backend/app/auth.py`
- `backend/app/seed.py`
- `backend/app/main.py`

**Frontend (new — scaffolded + written):**
- `frontend/` (entire Vite project)
- `frontend/src/api/client.js`
- `frontend/src/context/AuthContext.jsx`
- `frontend/src/pages/LoginPage.jsx`
- `frontend/src/App.jsx` (replaced)
- `frontend/src/index.css` (replaced)

---

## Implementation Steps

1. Create `backend/` structure + `requirements.txt`
2. Write `config.py`, `database.py`
3. Write `models.py` (all 9 entities + enums)
4. Write `schemas.py` (LoginRequest + UserResponse)
5. Write `crud.py` (get_user_by_id, get_user_by_email)
6. Write `auth.py` (get_current_user, require_role)
7. Write `seed.py` (all seed data)
8. Write `main.py` (app + CORS + lifespan + auth routes)
9. Set up venv + install deps
10. Scaffold frontend with Vite
11. Write `client.js`, `AuthContext.jsx`, `LoginPage.jsx`, `App.jsx`, `index.css`
12. Test: `rm backend/app.db` → start uvicorn → verify `/docs` → test login → start frontend → verify login flow

---

## AC → Test Targets

| AC | Type | Assert |
|---|---|---|
| AC-01 | Backend unit | POST /api/auth/login with valid email → 200 + user fields |
| AC-05 | Backend unit | POST /api/auth/login with unknown email → 404 |
| AC-06 | Backend unit | GET /api/auth/me with no header → 401 |
| AC-07 | Backend unit | GET manager endpoint with employee X-User-Id → 403 |
| AC-03 | Backend unit | After `create_all`, all 9 tables exist, seed data present |
