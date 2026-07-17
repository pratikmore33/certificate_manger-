# Plan 04 — Completion & Reimbursement
**Spec:** 04-completion-reimbursement.md
**Status:** Approved

---

## Layer Order

ai.py (new) → schemas → crud → routes → client.js → components

---

## 1. AI module (`backend/app/ai.py`) — new file

```python
import base64, json
from pathlib import Path
from openai import OpenAI
from .models import CertificationRequest, ReimbursementClaim, User

_client = OpenAI()   # reads OPENAI_API_KEY automatically

def extract_and_verify(file_path, request, claim, employee) -> dict:
    try:
        with open(file_path, "rb") as f:
            file_bytes = f.read()
        b64 = base64.b64encode(file_bytes).decode()
        suffix = Path(file_path).suffix.lower()
        mime = "application/pdf" if suffix == ".pdf" else f"image/{suffix.lstrip('.')}"

        response = _client.chat.completions.create(
            model="gpt-4o",
            response_format={"type": "json_object"},
            messages=[system_msg, user_msg_with_image_and_prompt],
        )
        result = json.loads(response.choices[0].message.content)
        result["confidence_score"] = max(0.0, min(1.0, float(result.get("confidence_score", 0.0))))
        return result
    except Exception:
        return {
            "extracted": {},
            "confidence_score": 0.0,
            "discrepancies": [],
            "recommendation": "REVIEW",
            "reason": "AI extraction unavailable — manual review required.",
        }
```

Returns dict with keys: `extracted`, `confidence_score`, `discrepancies`, `recommendation`, `reason`.

---

## 2. Schemas (`backend/app/schemas.py`)

Add:

```python
class ReimbursementResponse(BaseModel):
    id: int
    request_id: int
    certificate_file_url: str
    claimed_amount: float
    reimbursement_status: str
    reviewed_by: Optional[int]
    reviewed_at: Optional[datetime]
    review_comment: Optional[str]
    model_config = {"from_attributes": True}

class AIVerificationResultResponse(BaseModel):
    id: int
    reimbursement_claim_id: int
    extracted_json: dict
    confidence_score: float
    discrepancies: list
    ai_recommendation: str
    ai_reason_text: str
    created_at: datetime
    model_config = {"from_attributes": True}

class ReimbursementDetailResponse(ReimbursementResponse):
    ai_result: Optional[AIVerificationResultResponse] = None

class ReimbursementDecision(BaseModel):
    reimbursement_status: str   # "REIMBURSED" or "REJECTED"
    review_comment: str

    @field_validator('reimbursement_status')
    @classmethod
    def valid_status(cls, v):
        if v not in ('REIMBURSED', 'REJECTED'):
            raise ValueError('must be REIMBURSED or REJECTED')
        return v

    @field_validator('review_comment')
    @classmethod
    def not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('review_comment is required')
        return v.strip()
```

Update `RequestDetailResponse` to include `reimbursement: Optional[ReimbursementResponse] = None`.

---

## 3. CRUD helpers (`backend/app/crud.py`)

```python
def create_reimbursement(db, request_id, file_url, file_hash, claimed_amount) -> ReimbursementClaim
    # Checks request.status == APPROVED and completion_status == COMPLETED → 400
    # Checks existing claim → 409
    # Creates ReimbursementClaim(reimbursement_status=PENDING_REVIEW)
    # Writes AuditLog(action=REIMBURSEMENT_SUBMITTED)

def get_reimbursement_by_request(db, request_id) -> Optional[ReimbursementClaim]

def save_ai_result(db, claim_id, result_dict) -> AIVerificationResult
    # Creates AIVerificationResult from result dict
    # Writes AuditLog(action=AI_VERIFIED, request_id=claim.request_id)

def decide_reimbursement(db, claim, data: ReimbursementDecision, manager_id) -> ReimbursementClaim
    # Sets reimbursement_status, reviewed_by, reviewed_at=utcnow, review_comment
    # Writes AuditLog(action=REIMBURSEMENT_APPROVED or REIMBURSEMENT_REJECTED)
```

---

## 4. Routes (`backend/app/main.py`)

```
POST  /api/requests/{id}/reimbursement          EMPLOYEE(own) → multipart upload → 201
POST  /api/requests/{id}/reimbursement/verify   MANAGER → AI verify → 200
GET   /api/requests/{id}/reimbursement          EMPLOYEE(own) or MANAGER → detail → 200/404
PATCH /api/requests/{id}/reimbursement/decision MANAGER → decide → 200
```

**Upload route:**
- Accept `file: UploadFile`, `claimed_amount: float = Form(...)`
- Ownership check: req.employee_id == current_user.id → 403
- State check: req.status == APPROVED and req.completion_status == COMPLETED → 400
- Existing claim check → 409
- Save file to `uploads/<uuid>_<original_filename>`, compute SHA-256
- Call `create_reimbursement()`

**Verify route (calls ai.py):**
- Fetch claim → 404 if missing
- Call `extract_and_verify()` synchronously (run in threadpool via `asyncio` or just sync since uvicorn handles it)
- Call `save_ai_result()`
- Return `AIVerificationResultResponse`

**GET reimbursement route:**
- Access: EMPLOYEE must own req; MANAGER allowed for any
- 404 if no claim exists

---

## 5. Frontend API client (`frontend/src/api/client.js`)

```js
export const uploadReimbursement = (requestId, formData) =>
  fetchJSON(`/api/requests/${requestId}/reimbursement`, { method: 'POST', body: formData })

export const verifyReimbursement = (requestId) =>
  jsonRequest('POST', `/api/requests/${requestId}/reimbursement/verify`, {})

export const getReimbursement = (requestId) =>
  fetchJSON(`/api/requests/${requestId}/reimbursement`)

export const decideReimbursement = (requestId, body) =>
  jsonRequest('PATCH', `/api/requests/${requestId}/reimbursement/decision`, body)
```

---

## 6. Components / Pages

### `frontend/src/components/FileUpload.jsx`
- `claimed_amount` number input + file input (accept: image/*, .pdf)
- Submits FormData via `uploadReimbursement()`
- Shows upload progress (disabled state) + success/error

### `frontend/src/components/AIVerificationPanel.jsx`
- Shows confidence score as a colored meter (green ≥ 0.8, yellow ≥ 0.5, red < 0.5)
- Lists discrepancies (field, extracted vs expected, severity badge)
- Shows `ai_recommendation` badge + `ai_reason_text`
- "Run AI Verification" button → calls `verifyReimbursement()` → refreshes

### `frontend/src/components/ReimbursementReviewPanel.jsx`
- Combines: claim summary (amount, file link, status) + AIVerificationPanel + decision buttons
- Used inside `DecisionCard` when claim exists

### `RequestCard.jsx` updates
- For APPROVED+COMPLETED requests with `completion_status=COMPLETED` and no reimbursement: show "Upload Certificate" button → toggles `FileUpload`
- Show reimbursement status badge if claim exists

### `DecisionCard.jsx` updates
- If req has reimbursement: show `ReimbursementReviewPanel` with verify + decision

---

## 7. AC → Test Targets

| AC | Test |
|----|------|
| AC-01 | POST multipart upload on APPROVED+COMPLETED → 201, file saved |
| AC-02 | Upload on NOT COMPLETED → 400 |
| AC-03 | Upload on PENDING (not APPROVED) → 400 |
| AC-04 | Second upload → 409 |
| AC-05 | Upload by non-owner → 403 |
| AC-06 | POST verify → 200, AIVerificationResult in DB (mock OpenAI in test) |
| AC-07 | Verify with no claim → 404 |
| AC-08 | PATCH decision REIMBURSED → 200 |
| AC-09 | PATCH decision REJECTED → 200 |
| AC-10 | GET reimbursement → detail with ai_result |
| AC-13 | OpenAI error → still 200 with fallback result |

---

## Files Touched

- `backend/app/ai.py` — new file
- `backend/app/schemas.py` — 4 new schemas + update RequestDetailResponse
- `backend/app/crud.py` — 4 new helpers
- `backend/app/main.py` — 4 new routes + Form/UploadFile imports
- `frontend/src/api/client.js` — 4 new functions
- `frontend/src/components/FileUpload.jsx` — new
- `frontend/src/components/AIVerificationPanel.jsx` — new
- `frontend/src/components/ReimbursementReviewPanel.jsx` — new
- `frontend/src/components/RequestCard.jsx` — add upload button
- `frontend/src/components/DecisionCard.jsx` — add reimbursement panel
- `tests/backend/test_reimbursement.py` — new test file
