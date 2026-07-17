# Design Document — Certification Request & Approval Workflow Platform
**PRD Ref:** HACK-CERT-01 · **Status:** Ready for implementation

---

## 1. System Overview

A full-stack web application that replaces email/spreadsheet-based certification workflows with a structured, auditable, AI-assisted pipeline. The system covers the complete lifecycle: request submission → manager decision → employee completion → certificate upload → AI verification → reimbursement decision → admin analytics.

```
┌────────────────────────────────────────────────────────────────────┐
│                         BROWSER (React 18 + Vite)                  │
│  LoginPage │ EmployeeDashboard │ ManagerQueue │ AdminDashboard …   │
│  src/api/client.js  (fetchJSON wrapper, all endpoint exports)      │
└──────────────────────────────┬─────────────────────────────────────┘
                               │ HTTP / JSON  (VITE_API_BASE_URL)
┌──────────────────────────────▼─────────────────────────────────────┐
│                   FastAPI  (uvicorn, port 8000)                     │
│  main.py — routes + auth middleware                                 │
│  auth.py — login, get_current_user dependency                       │
│  ai.py   — OpenAI multimodal extraction + cross-check             │
│  crud.py — DB helpers (no HTTP awareness)                           │
│  schemas.py — Pydantic request/response shapes                      │
│  models.py  — SQLAlchemy ORM entities                               │
│  seed.py    — idempotent seed helpers called from lifespan          │
│  database.py — engine + Base + get_db                               │
└──────────┬───────────────────────────┬──────────────────────────────┘
           │ SQLite (app.db)           │ OpenAI API (gpt-4o)
           ▼                           ▼
     backend/app.db             Certificate extraction
     (no migrations;            + cross-check + recommendation
      rm to reset)
```

---

## 2. Technology Stack

| Layer | Choice | Reason |
|---|---|---|
| Backend framework | FastAPI | Project convention; async-ready |
| ORM | SQLAlchemy 2.x (mapped_column style) | Project convention |
| DB | SQLite (`backend/app.db`) | Zero-config, demo-friendly |
| Auth | Session token in header (`X-User-Id`) | Demo-speed; seeded users, no real password hash needed |
| File storage | Local disk (`backend/uploads/`) | Simpler for demo; URL = `/uploads/<filename>` |
| AI | `openai` SDK — `gpt-4o` | Multimodal (PDF/image), structured JSON output via `response_format` |
| Frontend | React 18 + Vite | Project convention |
| Styling | Plain CSS (`src/index.css`) | Project convention |
| HTTP client | Hand-rolled `fetchJSON` | Project convention; no axios/React Query |

---

## 3. Repository Structure

```
hackathon/
├── CLAUDE.md
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py          # FastAPI app, all route handlers, lifespan
│   │   ├── database.py      # engine, Base, get_db session dependency
│   │   ├── config.py        # Settings (pydantic-settings, .env overrides)
│   │   ├── models.py        # All SQLAlchemy ORM models
│   │   ├── schemas.py       # All Pydantic schemas (Base/Create/Update/Response)
│   │   ├── crud.py          # All DB helpers — no HTTP, no status codes
│   │   ├── auth.py          # login helper + get_current_user dependency
│   │   ├── ai.py            # Claude extraction, cross-check, recommendation
│   │   └── seed.py          # Idempotent seed helpers
│   ├── uploads/             # Uploaded certificate files (gitignored)
│   ├── requirements.txt
│   ├── .env                 # OPENAI_API_KEY, DATABASE_URL
│   └── app.db               # Auto-created (gitignored)
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   │   └── client.js    # fetchJSON + every named endpoint export
│   │   ├── context/
│   │   │   └── AuthContext.jsx   # current user + login/logout
│   │   ├── pages/
│   │   │   ├── LoginPage.jsx
│   │   │   ├── EmployeeDashboard.jsx
│   │   │   ├── NewRequestPage.jsx
│   │   │   ├── CompletionPage.jsx
│   │   │   ├── ManagerQueue.jsx
│   │   │   ├── ManagerDecisionPage.jsx
│   │   │   ├── ReimbursementReviewPage.jsx
│   │   │   ├── TeamBudgetPage.jsx
│   │   │   ├── RequestDetailPage.jsx
│   │   │   └── AdminDashboard.jsx
│   │   ├── components/
│   │   │   ├── RequestCard.jsx
│   │   │   ├── NewRequestForm.jsx
│   │   │   ├── CompletionForm.jsx
│   │   │   ├── EmployeeContextPanel.jsx
│   │   │   ├── AuditTimeline.jsx
│   │   │   ├── AIVerificationPanel.jsx
│   │   │   ├── BudgetMeter.jsx
│   │   │   ├── SuggestedCertPanel.jsx
│   │   │   └── FileUpload.jsx
│   │   ├── App.jsx           # Router + auth-gated layout
│   │   ├── main.jsx
│   │   └── index.css
│   ├── .env                  # VITE_API_BASE_URL=http://localhost:8000
│   ├── package.json
│   └── vite.config.js
```

---

## 4. Data Model

### 4.1 Enumerations

```python
# All defined in models.py as Python Enum, stored as VARCHAR in SQLite

class AppRole(str, Enum):
    EMPLOYEE = "EMPLOYEE"
    MANAGER  = "MANAGER"
    ADMIN    = "ADMIN"

class JobRole(str, Enum):
    BACKEND_DEVELOPER   = "BACKEND_DEVELOPER"
    FRONTEND_DEVELOPER  = "FRONTEND_DEVELOPER"
    DEVOPS_ENGINEER     = "DEVOPS_ENGINEER"
    AI_ML_ENGINEER      = "AI_ML_ENGINEER"
    DATA_ENGINEER       = "DATA_ENGINEER"

class Proficiency(str, Enum):
    BEGINNER     = "BEGINNER"
    INTERMEDIATE = "INTERMEDIATE"
    ADVANCED     = "ADVANCED"

class RequestStatus(str, Enum):
    PENDING  = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"

class CompletionStatus(str, Enum):
    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED   = "COMPLETED"

class ExamResult(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"

class ReimbursementStatus(str, Enum):
    NOT_SUBMITTED  = "NOT_SUBMITTED"
    PENDING_REVIEW = "PENDING_REVIEW"
    REIMBURSED     = "REIMBURSED"
    REJECTED       = "REJECTED"

class AuditAction(str, Enum):
    SUBMITTED               = "SUBMITTED"
    APPROVED                = "APPROVED"
    REJECTED                = "REJECTED"
    COMMENTED               = "COMMENTED"
    PROGRESS_UPDATED        = "PROGRESS_UPDATED"
    COMPLETED               = "COMPLETED"
    AI_VERIFIED             = "AI_VERIFIED"
    REIMBURSEMENT_SUBMITTED = "REIMBURSEMENT_SUBMITTED"
    REIMBURSEMENT_APPROVED  = "REIMBURSEMENT_APPROVED"
    REIMBURSEMENT_REJECTED  = "REIMBURSEMENT_REJECTED"

class AIRecommendation(str, Enum):
    APPROVE = "APPROVE"
    REVIEW  = "REVIEW"
    REJECT  = "REJECT"
```

### 4.2 ORM Models

```
User ──────────────────────────────────────────────────────────
  id                INT PK
  name              VARCHAR NOT NULL
  email             VARCHAR UNIQUE NOT NULL
  app_role          VARCHAR NOT NULL  (AppRole enum)
  job_role          VARCHAR NULLABLE  (JobRole enum; NULL for ADMIN/MANAGER)
  manager_id        INT FK→User NULLABLE
  department        VARCHAR NULLABLE
  created_at        DATETIME DEFAULT utcnow

Skill ─────────────────────────────────────────────────────────
  id                INT PK
  name              VARCHAR UNIQUE NOT NULL
  category          VARCHAR NOT NULL

UserSkill (join) ──────────────────────────────────────────────
  id                INT PK
  user_id           INT FK→User NOT NULL
  skill_id          INT FK→Skill NOT NULL
  proficiency       VARCHAR NULLABLE  (Proficiency enum)

UserCertification ─────────────────────────────────────────────
  id                INT PK
  user_id           INT FK→User NOT NULL
  cert_name         VARCHAR NOT NULL
  provider          VARCHAR NOT NULL
  obtained_date     DATE NOT NULL
  expiry_date       DATE NULLABLE

JobRoleCertificationSuggestion ────────────────────────────────
  id                INT PK
  job_role          VARCHAR NOT NULL  (JobRole enum)
  suggested_cert_name VARCHAR NOT NULL
  provider          VARCHAR NOT NULL
  related_skill     VARCHAR NULLABLE
  priority          INT DEFAULT 1

CertificationRequest ──────────────────────────────────────────
  id                INT PK
  employee_id       INT FK→User NOT NULL
  cert_name         VARCHAR NOT NULL
  provider          VARCHAR NOT NULL
  justification     TEXT NOT NULL
  exam_cost_estimate FLOAT NOT NULL
  target_date       DATE NOT NULL
  skill_tag         VARCHAR NULLABLE
  status            VARCHAR DEFAULT "PENDING"    (RequestStatus)
  submitted_at      DATETIME DEFAULT utcnow
  decided_at        DATETIME NULLABLE
  decided_by        INT FK→User NULLABLE
  decision_comment  TEXT NULLABLE
  completion_status VARCHAR DEFAULT "NOT_STARTED" (CompletionStatus)
  result            VARCHAR NULLABLE              (ExamResult)
  score             FLOAT NULLABLE
  actual_completion_date DATE NULLABLE
  expiry_date       DATE NULLABLE

ReimbursementClaim ────────────────────────────────────────────
  id                INT PK
  request_id        INT FK→CertificationRequest UNIQUE NOT NULL
  certificate_file_url   VARCHAR NOT NULL
  certificate_file_hash  VARCHAR NOT NULL         (SHA-256; P1 duplicate check)
  claimed_amount    FLOAT NOT NULL
  reimbursement_status VARCHAR DEFAULT "PENDING_REVIEW" (ReimbursementStatus)
  reviewed_by       INT FK→User NULLABLE
  reviewed_at       DATETIME NULLABLE
  review_comment    TEXT NULLABLE

AIVerificationResult ──────────────────────────────────────────
  id                INT PK
  reimbursement_claim_id INT FK→ReimbursementClaim UNIQUE NOT NULL
  extracted_json    JSON NOT NULL           (holder_name, cert_name, provider, issue_date, score, cert_id)
  confidence_score  FLOAT NOT NULL          (0.0–1.0)
  discrepancies     JSON NOT NULL           ([{field, extracted, expected, severity}])
  ai_recommendation VARCHAR NOT NULL        (AIRecommendation)
  ai_reason_text    TEXT NOT NULL
  created_at        DATETIME DEFAULT utcnow

AuditLog ──────────────────────────────────────────────────────
  id                INT PK
  request_id        INT FK→CertificationRequest NOT NULL
  actor_id          INT FK→User NULLABLE        (NULL = system/AI)
  action            VARCHAR NOT NULL             (AuditAction)
  old_status        VARCHAR NULLABLE
  new_status        VARCHAR NULLABLE
  comment           TEXT NULLABLE
  created_at        DATETIME DEFAULT utcnow

TeamBudget ────────────────────────────────────────────────────
  id                INT PK
  manager_id        INT FK→User NOT NULL
  period            VARCHAR NOT NULL             (e.g. "2025-H1")
  allocated_amount  FLOAT NOT NULL
  period_start      DATE NOT NULL
  period_end        DATE NOT NULL
```

### 4.3 Entity Relationship Diagram

```
User ──< CertificationRequest (as employee_id)
User ──< CertificationRequest (as decided_by)
User ──< UserSkill >── Skill
User ──< UserCertification
User ──< TeamBudget (as manager_id)
User ──< User (self-ref: manager_id)

CertificationRequest ──1 ReimbursementClaim
CertificationRequest ──< AuditLog
ReimbursementClaim ──1 AIVerificationResult

JobRoleCertificationSuggestion  (standalone; joined at query time on User.job_role)
```

---

## 5. Authentication Design

Demo-speed auth: no real password hashing. The login endpoint accepts `email` only (or `email + password` with seeded plaintext), returns the full `UserResponse`. The frontend stores this in `AuthContext` (React Context + `localStorage`). Every API request sends `X-User-Id: <id>` header. The `get_current_user` dependency reads this header and fetches the user.

**Role enforcement in routes:**
```python
# auth.py
def require_role(*roles: AppRole):
    def dep(current_user: User = Depends(get_current_user)):
        if current_user.app_role not in roles:
            raise HTTPException(403, "Insufficient permissions")
        return current_user
    return dep

# Usage in routes:
employee = Depends(require_role(AppRole.EMPLOYEE))
manager  = Depends(require_role(AppRole.MANAGER))
admin    = Depends(require_role(AppRole.ADMIN))
manager_or_admin = Depends(require_role(AppRole.MANAGER, AppRole.ADMIN))
```

---

## 6. API Contract

All endpoints under `/api`. Standard error envelope: `{"detail": "plain message"}`. `fetchJSON` on the frontend unwraps all error shapes automatically.

### 6.1 Auth

| Method | Path | Auth | Request Body | Response | Status |
|---|---|---|---|---|---|
| POST | `/api/auth/login` | None | `{email}` | `UserResponse` | 200 / 404 |
| GET | `/api/auth/me` | Any | — | `UserResponse` | 200 |

### 6.2 Certification Requests

| Method | Path | Auth | Request Body | Response | Status |
|---|---|---|---|---|---|
| POST | `/api/requests` | EMPLOYEE | `RequestCreate` | `RequestResponse` | 201 / 409 (duplicate active) |
| GET | `/api/requests/me` | EMPLOYEE | — | `[RequestResponse]` | 200 |
| GET | `/api/requests/team` | MANAGER | — | `[RequestDetailResponse]` | 200 |
| GET | `/api/requests/:id` | Any (own or team or ADMIN) | — | `RequestDetailResponse` | 200 / 404 |
| PATCH | `/api/requests/:id/decision` | MANAGER | `{status, decision_comment}` | `RequestResponse` | 200 / 404 / 409 (already decided) |
| PATCH | `/api/requests/:id/progress` | EMPLOYEE (own) | `ProgressUpdate` | `RequestResponse` | 200 / 404 / 400 |
| GET | `/api/requests/:id/employee-context` | MANAGER | — | `EmployeeContextResponse` | 200 / 404 |

### 6.3 Team Budget

| Method | Path | Auth | Response | Status |
|---|---|---|---|---|
| GET | `/api/team/budget` | MANAGER | `TeamBudgetSummaryResponse` | 200 |
| GET | `/api/team/budget/by-employee` | MANAGER | `[EmployeeBudgetRowResponse]` | 200 |

### 6.4 Reimbursement

| Method | Path | Auth | Request | Response | Status |
|---|---|---|---|---|---|
| POST | `/api/requests/:id/reimbursement` | EMPLOYEE (own, APPROVED+COMPLETED) | `multipart: file + claimed_amount` | `ReimbursementResponse` | 201 / 400 / 409 (already submitted) |
| POST | `/api/requests/:id/reimbursement/verify` | MANAGER | — | `AIVerificationResultResponse` | 200 / 404 |
| GET | `/api/requests/:id/reimbursement` | MANAGER / EMPLOYEE (own) | — | `ReimbursementDetailResponse` | 200 / 404 |
| PATCH | `/api/requests/:id/reimbursement/decision` | MANAGER | `{reimbursement_status, review_comment}` | `ReimbursementResponse` | 200 / 404 |

### 6.5 User Profile Data

| Method | Path | Auth | Response | Status |
|---|---|---|---|---|
| GET | `/api/users/me/skills` | EMPLOYEE | `[UserSkillResponse]` | 200 |
| GET | `/api/users/me/certifications` | EMPLOYEE | `[UserCertificationResponse]` | 200 |
| GET | `/api/users/me/suggested-certifications` | EMPLOYEE | `[SuggestionResponse]` | 200 |

### 6.6 Admin Analytics

| Method | Path | Auth | Response | Status |
|---|---|---|---|---|
| GET | `/api/admin/requests` | ADMIN | `[RequestDetailResponse]` | 200 |
| GET | `/api/admin/analytics/summary` | ADMIN | `AnalyticsSummaryResponse` | 200 |
| GET | `/api/admin/analytics/skills` | ADMIN | `[SkillCoverageRow]` | 200 |
| GET | `/api/admin/analytics/teams` | ADMIN | `[TeamAnalyticsRow]` | 200 |

### 6.7 Key Pydantic Schemas

```python
# RequestCreate (POST /api/requests body)
cert_name: str (min_length=1)
provider: str (min_length=1)
justification: str (min_length=10)
exam_cost_estimate: float (gt=0)
target_date: date
skill_tag: str | None

# RequestResponse (base response — all lists)
id, employee_id, cert_name, provider, justification, exam_cost_estimate,
target_date, skill_tag, status, submitted_at, decided_at, decided_by,
decision_comment, completion_status, result, score, actual_completion_date,
expiry_date

# RequestDetailResponse extends RequestResponse — adds:
employee: UserResponse
reimbursement: ReimbursementResponse | None
audit_logs: [AuditLogResponse]

# ProgressUpdate (PATCH /api/requests/:id/progress body)
completion_status: CompletionStatus
result: ExamResult | None
score: float | None
actual_completion_date: date | None

# DecisionUpdate (PATCH /api/requests/:id/decision body)
status: Literal["APPROVED", "REJECTED"]
decision_comment: str (min_length=1)

# ReimbursementDetailResponse
id, request_id, certificate_file_url, certificate_file_hash,
claimed_amount, reimbursement_status, reviewed_by, reviewed_at,
review_comment, ai_result: AIVerificationResultResponse | None

# AIVerificationResultResponse
extracted_json: dict
confidence_score: float
discrepancies: list[dict]
ai_recommendation: AIRecommendation
ai_reason_text: str
created_at: datetime

# EmployeeContextResponse
employee: UserResponse
requests: [RequestResponse]           # all historical
total_estimated_spend: float
total_reimbursed: float
completed_count: int
approved_count: int
rejected_count: int
current_period_spend: float           # sum of approved in current budget period

# TeamBudgetSummaryResponse
period: str
allocated_amount: float
spent_amount: float          # sum of exam_cost_estimate for APPROVED requests
reimbursed_amount: float     # sum of claimed_amount for REIMBURSED claims
remaining_amount: float      # allocated - reimbursed

# AnalyticsSummaryResponse
total_requests: int
pending: int
approved: int
rejected: int
completed: int
reimbursed: int
approval_rate: float
total_estimated_spend: float
total_reimbursed: float
wasted_spend: float          # sum of exam_cost_estimate for REJECTED requests

# SuggestionResponse
id: int
suggested_cert_name: str
provider: str
related_skill: str | None
priority: int
already_held: bool           # True if in UserCertification for this user
```

### 6.8 Status Code Decisions

| Scenario | Code |
|---|---|
| Create success | 201 |
| Delete / no-body success | 204 |
| Missing resource | 404 |
| Duplicate active request | 409 |
| Request already decided | 409 |
| Reimbursement already submitted | 409 |
| State-transition not allowed (e.g. mark complete before approved) | 400 |
| Wrong role | 403 |
| Validation failure | 422 (automatic) |

---

## 7. State Machine

### 7.1 CertificationRequest

```
                     ┌──────────┐
          submit     │ PENDING  │ decide (REJECT)──────────────► REJECTED
Employee ───────────►│          │
                     └────┬─────┘
                          │ decide (APPROVE)
                          ▼
                     ┌──────────────┐   mark progress
                     │  APPROVED    │──────────────────► IN_PROGRESS ──► COMPLETED
                     │ (NOT_STARTED)│                                        │
                     └──────────────┘                                        │ upload cert + claim
                                                                             ▼
                                                                      ReimbursementClaim created
                                                                      (PENDING_REVIEW)
```

### 7.2 ReimbursementClaim

```
(created on upload) ──► PENDING_REVIEW ──► AI verification runs
                              │
                    Manager reviews
                         /        \
                   REIMBURSED   REJECTED
```

**Invariant:** A `ReimbursementClaim` can only exist for a request with `status=APPROVED` and `completion_status=COMPLETED`.

---

## 8. AI Integration

**SDK:** `openai` Python package. Key: `OPENAI_API_KEY` in `backend/.env`. Model: `gpt-4o` (supports multimodal image + PDF page input).

### 8.1 Certificate Extraction (P0)

Triggered by `POST /api/requests/:id/reimbursement/verify` (manager action).

```python
# ai.py
import base64, json
from openai import OpenAI

client = OpenAI()   # reads OPENAI_API_KEY from env automatically

async def extract_and_verify(
    file_path: str,          # local path to uploaded certificate
    request: CertificationRequest,
    claim: ReimbursementClaim,
    employee: User,
) -> dict:
    """
    1. Read file bytes, base64-encode
    2. Call gpt-4o with vision message (image_url data URI)
    3. Parse JSON from response (response_format=json_object)
    4. Cross-check extracted fields against request fields
    5. Return dict matching AIVerificationResult columns
    """
    with open(file_path, "rb") as f:
        file_bytes = f.read()
    b64 = base64.b64encode(file_bytes).decode()

    # Detect MIME type for the data URI
    suffix = Path(file_path).suffix.lower()
    mime = "application/pdf" if suffix == ".pdf" else f"image/{suffix.lstrip('.')}"

    response = client.chat.completions.create(
        model="gpt-4o",
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a certificate verification assistant. "
                    "Extract structured data from the certificate document and compare it "
                    "to the expected request data. Return only valid JSON."
                ),
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime};base64,{b64}"},
                    },
                    {
                        "type": "text",
                        "text": f"""Extract the following fields from this certificate document:
{{
  "holder_name": "full name on certificate",
  "cert_name": "certification title",
  "provider": "issuing organization",
  "issue_date": "YYYY-MM-DD",
  "expiry_date": "YYYY-MM-DD or null",
  "score": "numeric value or null",
  "cert_id": "certificate ID or null"
}}

Then compare each field against these expected values from the employee's request:
- Employee name: {employee.name}
- Certification: {request.cert_name}
- Provider: {request.provider}
- Score claimed: {claim.score}

Return this exact JSON structure:
{{
  "extracted": {{ ...the fields above... }},
  "confidence_score": <float 0.0–1.0>,
  "discrepancies": [
    {{"field": "holder_name", "extracted": "...", "expected": "...", "severity": "HIGH|MEDIUM|LOW"}}
  ],
  "recommendation": "APPROVE|REVIEW|REJECT",
  "reason": "One sentence explanation for the manager"
}}""",
                    },
                ],
            },
        ],
    )

    result = json.loads(response.choices[0].message.content)
    return result
```

**Prompt notes:**
- `response_format={"type": "json_object"}` forces `gpt-4o` to return valid JSON — no markdown fences to strip.
- For PDF files: `gpt-4o` accepts PDF as a base64 data URI with `mime = "application/pdf"`. For multi-page PDFs, only the first page is typically used; for demo purposes this is sufficient.

**Confidence scoring logic (computed by the model; backend validates range):**
- 0 discrepancies → model should return ~0.90–0.95
- 1 LOW severity → ~0.80
- 1 MEDIUM → ~0.65
- 1 HIGH (name mismatch, wrong cert name) → ~0.30 → REVIEW
- Multiple HIGH → ~0.10 → REJECT

Backend clamps the returned value: `confidence_score = max(0.0, min(1.0, result["confidence_score"]))`.

**Failure handling:**
- Any `openai.OpenAIError` or `json.JSONDecodeError` → catch and return:
  ```python
  {
    "extracted": {},
    "confidence_score": 0.0,
    "discrepancies": [],
    "recommendation": "REVIEW",
    "reason": "AI extraction unavailable — manual review required."
  }
  ```
- Never raise HTTP 500 from `ai.py`; always produce a result row.

### 8.2 Manager Recommendation (P1)

Chained text-only call after extraction — uses employee context + extracted confidence:

```python
def generate_recommendation(
    employee_context: dict,   # from GET /api/requests/:id/employee-context
    confidence_score: float,
    discrepancies: list,
) -> str:
    prompt = f"""
Employee history: {employee_context['completed_count']} certifications completed,
{employee_context['total_reimbursed']} INR reimbursed to date.
Certificate extraction confidence: {confidence_score:.0%}.
Discrepancies found: {len(discrepancies)}.

In one sentence, recommend APPROVE, REVIEW, or REJECT for this reimbursement claim and explain why.
"""
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content.strip()
```

Append this sentence to `ai_reason_text` (separated by `\n\n---\n`).

### 8.3 Duplicate File Hash Check (P1)

Non-AI — pure Python:
```python
import hashlib
file_hash = hashlib.sha256(file_bytes).hexdigest()
existing = db.query(ReimbursementClaim).filter_by(certificate_file_hash=file_hash).first()
if existing and existing.request_id != request_id:
    raise HTTPException(409, "This certificate file has already been submitted for another request.")
```

---

## 9. Frontend Architecture

### 9.1 Auth Context

```jsx
// context/AuthContext.jsx
const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => JSON.parse(localStorage.getItem('user')))
  const login = async (email) => { ... }   // calls POST /api/auth/login
  const logout = () => { setUser(null); localStorage.removeItem('user') }
  return <AuthContext.Provider value={{ user, login, logout }}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
```

Every API call sends `X-User-Id` header via `client.js`:
```js
const BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

async function fetchJSON(path, init = {}) {
  const user = JSON.parse(localStorage.getItem('user') ?? 'null')
  const headers = { 'Content-Type': 'application/json', ...(init.headers ?? {}) }
  if (user) headers['X-User-Id'] = user.id
  const res = await fetch(BASE + path, { ...init, headers })
  if (res.status === 204) return null
  const body = await res.json()
  if (!res.ok) {
    const msg = Array.isArray(body.detail)
      ? body.detail.map(e => e.msg).join('; ')
      : body.detail ?? `HTTP ${res.status}`
    throw new Error(msg)
  }
  return body
}
```

### 9.2 Routing

```jsx
// App.jsx — react-router-dom v6
<Routes>
  <Route path="/login" element={<LoginPage />} />
  <Route element={<ProtectedLayout />}>
    {/* EMPLOYEE */}
    <Route path="/" element={<EmployeeDashboard />} />
    <Route path="/requests/new" element={<NewRequestPage />} />
    <Route path="/requests/:id/complete" element={<CompletionPage />} />
    {/* MANAGER */}
    <Route path="/manager/queue" element={<ManagerQueue />} />
    <Route path="/manager/requests/:id" element={<ManagerDecisionPage />} />
    <Route path="/manager/requests/:id/reimbursement" element={<ReimbursementReviewPage />} />
    <Route path="/manager/budget" element={<TeamBudgetPage />} />
    {/* SHARED */}
    <Route path="/requests/:id" element={<RequestDetailPage />} />
    {/* ADMIN */}
    <Route path="/admin" element={<AdminDashboard />} />
  </Route>
</Routes>
```

`ProtectedLayout` reads `useAuth()` and redirects to `/login` if no user. Role-based nav tabs show only links appropriate to the user's `app_role`.

### 9.3 Page → Component Map

**EmployeeDashboard**
```
EmployeeDashboard (section component)
├── useApi(getMyRequests) → stats summary cards (total, pending, approved, completed)
├── SuggestedCertPanel (useApi(getSuggestedCerts)) — P1
│   └── clickable cert → pre-fills NewRequestForm
├── RequestCard[] (list of own requests)
│   └── status badge + completion_status badge + reimbursement_status indicator
└── "New Request" button → /requests/new
```

**ManagerDecisionPage**
```
ManagerDecisionPage (section component — owns decision mutation state)
├── useApi(getRequest) → request details
├── EmployeeContextPanel
│   ├── useApi(getEmployeeContext) → spend/history sidebar
│   └── BudgetMeter (allocated vs spent for current period)
├── Decision form (Approve / Reject + comment) → PATCH /api/requests/:id/decision
└── AuditTimeline (read-only)
```

**ReimbursementReviewPage**
```
ReimbursementReviewPage (section component — owns verify + decision mutation state)
├── useApi(getReimbursement) → claim + AI result
├── AIVerificationPanel
│   ├── Confidence badge (color: green ≥0.80, yellow ≥0.50, red <0.50)
│   ├── Extracted fields vs request fields table
│   ├── Discrepancies list (severity-colored)
│   └── AI recommendation banner (APPROVE=green / REVIEW=yellow / REJECT=red)
├── "Run AI Verification" button → POST verify (if not yet done)
└── Reimbursement decision form (REIMBURSED / REJECTED + comment)
```

**AdminDashboard**
```
AdminDashboard
├── useApi(getAnalyticsSummary) → KPI row (approval rate, spend, realized vs wasted)
├── useApi(getTeamAnalytics) → job_role × suggestion coverage table
└── useApi(getSkillAnalytics) → top skills bar chart (plain CSS bar)
```

### 9.4 Component Props Contracts

```jsx
// RequestCard
<RequestCard
  request={RequestResponse}
  onViewDetail={() => navigate(`/requests/${id}`)}
  showEmployee={bool}     // true in manager views
/>

// EmployeeContextPanel
<EmployeeContextPanel
  requestId={number}      // fetches context internally
  allocatedBudget={number}
/>

// AIVerificationPanel
<AIVerificationPanel
  result={AIVerificationResultResponse | null}
  claim={ReimbursementResponse}
  request={RequestResponse}
  onRunVerification={() => ...}
  verifying={bool}
/>

// AuditTimeline
<AuditTimeline
  logs={AuditLogResponse[]}   // already fetched by parent
/>

// SuggestedCertPanel
<SuggestedCertPanel
  onSelect={(cert) => navigate('/requests/new', { state: { prefill: cert } })}
/>

// BudgetMeter
<BudgetMeter allocated={number} spent={number} reimbursed={number} />

// FileUpload
<FileUpload
  onFile={(file) => setFile(file)}    // parent owns the file ref
  accept="application/pdf,image/*"
  maxSizeMB={5}
/>
```

---

## 10. Seed Data Implementation

All seed logic in `backend/app/seed.py`, called from the `lifespan` handler after `create_all`. Each helper is idempotent (inserts only if table is empty or record not found by natural key).

### 10.1 Seed Users

```python
SEED_USERS = [
  {"name": "Admin User",    "email": "admin@demo.com",  "app_role": "ADMIN",    "job_role": None,                 "department": "HR"},
  {"name": "Rohan Verma",   "email": "rohan@demo.com",  "app_role": "MANAGER",  "job_role": None,                 "department": "Engineering"},
  {"name": "Neha Kulkarni", "email": "neha@demo.com",   "app_role": "MANAGER",  "job_role": None,                 "department": "Engineering"},
  {"name": "Priya Sharma",  "email": "priya@demo.com",  "app_role": "EMPLOYEE", "job_role": "BACKEND_DEVELOPER",  "manager": "rohan@demo.com"},
  {"name": "Arjun Mehta",   "email": "arjun@demo.com",  "app_role": "EMPLOYEE", "job_role": "DEVOPS_ENGINEER",    "manager": "rohan@demo.com"},
  {"name": "Sara Iqbal",    "email": "sara@demo.com",   "app_role": "EMPLOYEE", "job_role": "AI_ML_ENGINEER",     "manager": "rohan@demo.com"},
  {"name": "Kunal Bose",    "email": "kunal@demo.com",  "app_role": "EMPLOYEE", "job_role": "FRONTEND_DEVELOPER", "manager": "neha@demo.com"},
  {"name": "Divya Nair",    "email": "divya@demo.com",  "app_role": "EMPLOYEE", "job_role": "DATA_ENGINEER",      "manager": "neha@demo.com"},
]
```

Login uses email only — no password needed for demo. `POST /api/auth/login` body: `{"email": "priya@demo.com"}`.

### 10.2 Seed JobRoleCertificationSuggestions

From PRD Appendix A — 10 rows covering all 5 job roles. Stored as static reference; no user-editable admin UI.

### 10.3 Seed CertificationRequests

One per required status to ensure every screen has data on first load:

| Employee | Cert | Status | Completion | Reimbursement |
|---|---|---|---|---|
| Priya | Oracle Java | PENDING | NOT_STARTED | — |
| Arjun | CKA | APPROVED | NOT_STARTED | — |
| Sara | AWS ML Specialty | APPROVED | IN_PROGRESS | — |
| Kunal | Meta Frontend | APPROVED | COMPLETED | PENDING_REVIEW |
| Divya | Google Data Engineer | APPROVED | COMPLETED | REIMBURSED |
| Priya | Spring Cert (old) | REJECTED | NOT_STARTED | — |

### 10.4 Seed TeamBudgets

One per manager. Allocated high enough that at least one employee's requests approach the cap:
```python
{"manager": "rohan@demo.com",  "period": "2025-H1", "allocated_amount": 15000, ...}
{"manager": "neha@demo.com",   "period": "2025-H1", "allocated_amount": 12000, ...}
```

---

## 11. File Upload Design

`POST /api/requests/:id/reimbursement` uses `multipart/form-data`:
- Field `file`: the certificate (PDF or image)
- Field `claimed_amount`: float

Backend:
```python
from fastapi import UploadFile, File, Form
import hashlib, shutil, uuid

@app.post("/api/requests/{request_id}/reimbursement", status_code=201)
async def submit_reimbursement(
    request_id: int,
    file: UploadFile = File(...),
    claimed_amount: float = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(AppRole.EMPLOYEE))
):
    contents = await file.read()
    file_hash = hashlib.sha256(contents).hexdigest()
    filename = f"{uuid.uuid4()}_{file.filename}"
    save_path = Path("uploads") / filename
    with open(save_path, "wb") as f:
        f.write(contents)
    file_url = f"/uploads/{filename}"
    ...
```

Static serving of `uploads/` via `app.mount("/uploads", StaticFiles(directory="uploads"))`.

Frontend `FileUpload` component sends via `fetch` with `FormData`:
```js
export const submitReimbursement = (requestId, file, claimedAmount) => {
  const form = new FormData()
  form.append('file', file)
  form.append('claimed_amount', claimedAmount)
  return fetchJSON(`/api/requests/${requestId}/reimbursement`, {
    method: 'POST',
    body: form,
    headers: {},   // let browser set Content-Type with boundary
  })
}
```

Note: `fetchJSON` must NOT set `Content-Type: application/json` for multipart — pass `headers: {}` to override, or add a dedicated `uploadFile` helper.

---

## 12. Implementation Build Order

Follow the P0 → P1 → P2 tiers strictly. Within each tier, build backend then frontend for each slice, bottom-up (model → schema → crud → route → frontend).

### Tier P0 — Hours 0–3.5

1. **Scaffold** — `backend/` venv + requirements, `frontend/` Vite+React init, both `.env` files
2. **Data model + seed** — all models, `create_all`, seed functions, verify at `/docs`
3. **Auth** — `POST /api/auth/login`, `get_current_user`, `AuthContext`, `LoginPage` with user picker
4. **Employee: submit + portfolio**
   - `POST /api/requests` (duplicate-active check — P0)
   - `GET /api/requests/me`
   - `EmployeeDashboard` + `NewRequestForm`
5. **Manager: queue + decision**
   - `GET /api/requests/team`
   - `PATCH /api/requests/:id/decision`
   - `GET /api/requests/:id/employee-context`
   - `ManagerQueue` + `ManagerDecisionPage` + `EmployeeContextPanel`
6. **Employee: completion + upload**
   - `PATCH /api/requests/:id/progress`
   - `POST /api/requests/:id/reimbursement` (file upload)
   - `CompletionPage` + `FileUpload`
7. **AI extraction + cross-check**
   - `POST /api/requests/:id/reimbursement/verify` (gpt-4o call)
   - `AIVerificationResult` stored
8. **Manager: reimbursement review**
   - `GET /api/requests/:id/reimbursement`
   - `PATCH /api/requests/:id/reimbursement/decision`
   - `ReimbursementReviewPage` + `AIVerificationPanel`
9. **Audit log** — wire `AuditLog` writes into every state transition (steps 4–8)
10. **Admin dashboard**
    - `GET /api/admin/analytics/summary`
    - `AdminDashboard` KPI row + basic tables

### Tier P1 — Hours 3.5–4.5

11. **AI recommendation** — chained gpt-4o text call after extraction; append to `ai_reason_text`
12. **Team budget dashboard** — `GET /api/team/budget/by-employee`, `TeamBudgetPage`, `BudgetMeter`
13. **Amount-mismatch flag** — compare `claimed_amount` vs `exam_cost_estimate`; surface in `AIVerificationPanel`
14. **Duplicate file hash check** — SHA-256 uniqueness on upload
15. **Suggested certifications** — `GET /api/users/me/suggested-certifications`, `SuggestedCertPanel`, prefill hook

### Tier P2 — If time permits

16. Certificate expiry/renewal flag (warn if `expiry_date` within 90 days)
17. CSV export for admin analytics
18. SLA aging flags (highlight requests pending > N days)

---

## 13. Validation & Business Rules

| Rule | Tier | Enforced in |
|---|---|---|
| Employee cannot submit a new request if an active (PENDING or APPROVED+not-COMPLETED) request exists for the same cert | P0 | `crud.py` + 409 in route |
| `PATCH decision` is only allowed when `status=PENDING` | P0 | route 409 check |
| `PATCH progress` is only allowed when `status=APPROVED` | P0 | route 400 check |
| Reimbursement can only be submitted when `status=APPROVED` and `completion_status=COMPLETED` | P0 | route 400 check |
| `claimed_amount` > `exam_cost_estimate * 1.2` → flag discrepancy (not block) | P0 | `ai.py` discrepancy list |
| `actual_completion_date` before `target_date` or after `now + 30 days` → flag | P1 | `ai.py` discrepancy list |
| Same certificate file hash as existing claim → 409 | P1 | `crud.py` + 409 |
| Managers can only see/decide requests for their direct reports | P0 | `crud.py` filter by `employee.manager_id = manager.id` |
| Admin can read all data, cannot mutate anything | P0 | route `require_role` + no mutation routes for ADMIN |

---

## 14. Non-Functional Decisions

- **AI graceful failure:** wrap all `openai` calls in `try/except`; on any error produce a `REVIEW` recommendation with `"AI extraction unavailable — manual review required"`. Never let an AI error surface as HTTP 500.
- **File size cap:** reject files > 5MB at the route level (`if file.size > 5_000_000: raise HTTPException(400, "File must be under 5 MB")`).
- **CORS:** allow `http://localhost:5173` in dev (`CORSMiddleware` in `main.py`).
- **No migrations:** delete `backend/app.db` and restart to pick up any model change.
- **Immutable audit log:** `AuditLog` has no update/delete CRUD. Append-only.

---

## 15. Open Questions & Assumed Defaults

| Question | Assumed Default |
|---|---|
| Auth token format | `X-User-Id` header (integer) — demo only |
| File storage in prod | Local disk for MVP; structure allows easy swap to S3 |
| AI model | `gpt-4o` — multimodal, structured JSON output via `response_format` |
| Budget period for current period logic | "2025-H1" hardcoded in seed; route uses current date to find active budget row |
| Password for login | No password — email-only for demo speed |
| Suggested cert "already held" matching | Case-insensitive cert_name match against `UserCertification.cert_name` |
| Score field unit | Numeric (0–100 or 0–1000 depending on cert); stored as float, displayed as-is |
