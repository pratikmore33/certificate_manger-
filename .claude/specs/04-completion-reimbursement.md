# Spec 04 — Completion & Reimbursement
**Status:** Approved
**Branch:** feature/04-completion-reimbursement

---

## Problem Statement

Once a manager approves a certification request, the employee completes the exam and uploads their certificate for reimbursement. A manager then reviews the claim — assisted by OpenAI GPT-4o which extracts details from the certificate file and cross-checks them against the original request. This feature covers the entire post-approval lifecycle: upload → AI verify → manager approve/reject.

---

## User Stories

1. **As an EMPLOYEE with an APPROVED+COMPLETED request**, I can upload my certificate file and specify a claimed reimbursement amount.
2. **As a MANAGER**, I can trigger AI verification of an uploaded certificate so GPT-4o cross-checks the file against the original request.
3. **As a MANAGER**, I can view the AI verification result (extracted data, confidence score, discrepancies, recommendation) and then approve or reject the reimbursement claim.
4. **As an EMPLOYEE or MANAGER**, I can view the reimbursement detail for a request (file URL, claimed amount, AI result, decision).

---

## Acceptance Criteria

**AC-01 — Upload certificate (happy path)**
`POST /api/requests/:id/reimbursement` (multipart: `file` + `claimed_amount`) by the owning EMPLOYEE on an APPROVED+COMPLETED request returns 201 `ReimbursementResponse`. The file is saved to `uploads/` and served at `/uploads/<filename>`.

**AC-02 — Upload: wrong state (not COMPLETED)**
If `completion_status != COMPLETED` → 400 `"Request must be completed before submitting a reimbursement claim."`.

**AC-03 — Upload: wrong state (not APPROVED)**
If `status != APPROVED` → 400 same message.

**AC-04 — Upload: already submitted → 409**
Second upload on same request → 409 `"A reimbursement claim has already been submitted for this request."`.

**AC-05 — Upload: not owner → 403**
An EMPLOYEE who doesn't own the request → 403 `"You can only submit reimbursement for your own requests."`.

**AC-06 — AI verify (happy path)**
`POST /api/requests/:id/reimbursement/verify` (MANAGER) triggers GPT-4o extraction. Returns 200 `AIVerificationResultResponse` with `extracted_json`, `confidence_score`, `discrepancies`, `ai_recommendation`, `ai_reason_text`. A row is saved to `ai_verification_results`. An `AI_VERIFIED` audit log entry is added.

**AC-07 — AI verify: no reimbursement → 404**
Triggering verify when no `ReimbursementClaim` exists → 404 `"No reimbursement claim found for this request."`.

**AC-08 — Reimbursement decision: approve (happy path)**
`PATCH /api/requests/:id/reimbursement/decision` with `{reimbursement_status: "REIMBURSED", review_comment: "..."}` (MANAGER) returns 200. Sets `reviewed_by`, `reviewed_at`, `review_comment`. Writes audit log `REIMBURSEMENT_APPROVED`.

**AC-09 — Reimbursement decision: reject**
Same endpoint with `{reimbursement_status: "REJECTED", review_comment: "..."}` returns 200. Writes audit log `REIMBURSEMENT_REJECTED`.

**AC-10 — View reimbursement detail**
`GET /api/requests/:id/reimbursement` accessible to the owning EMPLOYEE and any MANAGER returns `ReimbursementDetailResponse` (includes `ai_result` if AI has been run, else null).

**AC-11 — Frontend: EmployeeDashboard shows upload option**
For APPROVED+COMPLETED requests with no reimbursement claim, the `RequestCard` shows an "Upload Certificate" button. Clicking opens `FileUpload` inline form.

**AC-12 — Frontend: ManagerQueue shows reimbursement badge**
`DecisionCard` shows a `PENDING_REVIEW` badge when a reimbursement claim is attached. Clicking "Review Reimbursement" opens the `ReimbursementReviewPanel` with the AI verification result and approve/reject buttons.

**AC-13 — AI failure fallback**
If OpenAI returns an error, the verify endpoint still returns 200 with `confidence_score=0.0`, `ai_recommendation="REVIEW"`, `ai_reason_text="AI extraction unavailable — manual review required."` — never 500.

---

## Out of Scope

- Duplicate file hash check (P1 — design doc §8.3)
- Team budget meter (feature 05)
- Admin analytics (feature 05)

---

## Open Questions

None.
