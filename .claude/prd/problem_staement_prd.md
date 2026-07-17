# Product Requirements Document
## Certification Request & Approval Workflow Platform

| | |
|---|---|
| **Problem ID** | HACK-CERT-01 |
| **Doc owner** | Product Manager (you) |
| **Format** | Individual, Spec-Driven Development |
| **Time-box** | 4–5 hours build |
| **Status** | **Final v4.0** — ready for architecture/design generation |

**Priority tiers used throughout this doc:**
- **P0 — Core.** The demo does not work without this. Never cut.
- **P1 — Strong differentiator.** Build after all P0 is working end-to-end. Cut if behind schedule.
- **P2 — Stretch.** Only if P0 + P1 are done with time to spare.

---

## 1. Problem Statement

Employee certification requests today move through email chains, spreadsheets, and manual HR tickets, creating four concrete failures:

1. **No structured intake** — requests lack consistent data, so managers can't triage quickly.
2. **No audit trail** — decisions and reasons live in inboxes, not a system of record.
3. **No visibility** — HR/Admin cannot answer spend, approval-rate, or skill-gap questions without manual reconciliation.
4. **No outcome or authenticity verification** — approval is disconnected from whether the certification was actually completed, and there's no check that a claimed certificate is genuine before money is reimbursed.
5. **No proactive skill-gap guidance** — employees don't know which certifications are relevant to their role unless they research it themselves.

**Goal:** Build a full-stack app covering submission → financially-informed manager decision → completion & certificate validation → AI-assisted verification → reimbursement decision → org-wide ROI reporting → role-based certification recommendations, with a complete audit trail throughout.

---

## 2. Objectives & Success Metrics

| Objective | Metric (demo-able) |
|---|---|
| Replace email/spreadsheet intake | Employee submits a structured request in < 60 sec |
| Financially-informed manager decisions | Manager sees team queue + per-employee spend/completion history in one view |
| Auditability | Every state change logged with actor + timestamp, immutable |
| Org visibility & ROI | Admin dashboard shows realized vs wasted spend, approval rate, skill coverage |
| Outcome tracking | Every approved request has a completion status, not just an approval status |
| Certificate authenticity & reimbursement integrity | Uploaded certificates cross-checked against request data before reimbursement is approved |
| Manager efficiency via AI | Manager gets an AI-drafted verification summary + recommendation per request |
| **Role-relevant skill guidance** | **Employee dashboard surfaces certifications suggested for their job role, sourced from a seeded reference table** |

---

## 3. Personas & Roles

The app has **two independent role concepts** — keep these distinct in the design, they are not the same field:

- **`app_role`** — permission level: `EMPLOYEE`, `MANAGER`, `ADMIN`. Controls what you can *do* in the system.
- **`job_role`** — professional track/designation: e.g. `BACKEND_DEVELOPER`, `DEVOPS_ENGINEER`, `AI_ML_ENGINEER`, `FRONTEND_DEVELOPER`, `DATA_ENGINEER`. Used purely to drive **certification suggestions** and skill-gap reporting; it does not affect permissions.

| Persona | Core need | Access |
|---|---|---|
| **Employee** | Submit requests, track portfolio, upload certificate & claim reimbursement, see role-relevant suggestions | Own data only |
| **Manager** | Decide with financial + performance context, verify certificates (AI-assisted), approve reimbursement, see team budget | Own team only |
| **Admin / HR** | Org-wide ROI, spend, skill coverage across job roles | All data, read-only |

---

## 4. Scope

### 4.1 Core Workflow — P0
- Auth via seeded demo users, role-based (`app_role`)
- Employee: create request, "My Certifications" portfolio, view own skills & existing certifications
- Manager: team queue, approve/reject with mandatory comment, per-employee financial/performance context panel
- Notification of decision, immutable audit log on every state change
- Admin: spend, approval rate, status counts, skill coverage, realized vs wasted spend

### 4.2 Completion, Certificate Upload & Reimbursement — P0
1. Manager **Approves** → authorizes proceeding, does not pay out yet.
2. Employee completes exam, sets `IN_PROGRESS` → `COMPLETED`, enters Pass/Fail + score, **uploads certificate**, enters actual reimbursement amount.
3. **AI extraction** on the uploaded document → structured fields + confidence + discrepancy flags.
4. Manager opens **Reimbursement Review**: AI-extracted data vs request data, AI recommendation, final Approve/Reject with comment.
5. `reimbursement_status`: `NOT_SUBMITTED → PENDING_REVIEW → REIMBURSED / REJECTED`.

### 4.3 AI Integration — P0 (extraction + match) / P1 (recommendation, fraud checks)
See §6.

### 4.4 Manager Team Budget Dashboard — P1
Team allocated/spent/reimbursed/remaining + per-employee breakdown table.

### 4.5 Validation Gaps Addressed
- Duplicate/active request check — **P0**
- Duplicate certificate file hash check — **P1**
- Amount-mismatch validation — **P0**
- Date-consistency validation — **P1**
- Certificate expiry/renewal flag — **P2**

### 4.6 Skills & Role-Based Certification Suggestions — P1
- Every user has a `job_role` and a set of **skills** (seeded, many-to-many).
- Every user has a record of **certifications they already hold** (seeded, separate from request-lifecycle certifications — this represents pre-existing credentials, not ones requested through this app).
- A **static reference table** maps `job_role → suggested certifications` (hardcoded/seeded, not user-editable via UI in MVP).
- Employee dashboard shows a "Suggested for your role" panel, excluding certifications the employee already holds.

### 4.7 Out of Scope
- Multi-level approval chains, real payment execution, real cert-provider integrations, SSO/real OAuth, mobile app, RBAC beyond 3 app_roles, ROI-to-performance-review correlation, AI auto-approval (AI is always advisory — manager decides), user-editable suggestion mapping (seeded/static for MVP).

### 4.8 Bonus / Stretch — P2
Email notifications, AI chat assistant for managers, AI-generated skill-gap narrative for Admin, bulk manager actions, request withdrawal, CSV export, SLA aging flags.

---

## 5. User Stories with Acceptance Criteria

*(US-1–US-8: core submission/approval/audit/admin/portfolio/financial-panel — carried unchanged from prior draft. US-9–US-13: completion, AI extraction, reimbursement review, team budget, duplicate/amount checks — carried unchanged from prior draft. New story below.)*

### US-14 — Employee sees role-relevant suggested certifications — **P1**
**As an Employee, I want to see certifications recommended for my job role, so I know what to pursue even if I haven't researched it myself.**
- **AC1:** Given my `job_role` is set, When I open my dashboard, Then I see a "Suggested for you" panel listing certifications mapped to my `job_role` from the seeded reference table.
- **AC2:** Given I already hold a certification (in `UserCertification`) that matches a suggestion by name, Then it is excluded from the suggestion list or shown as "Already Held."
- **AC3:** Given I click a suggested certification, Then it pre-fills cert name + provider on the "New Request" form.
- **AC4:** Given Admin views org-wide skill coverage (US-6), Then the report can be read against each `job_role`'s suggested list to show gap % (e.g., "40% of DevOps Engineers hold a Kubernetes cert vs. suggested").

---

## 6. AI Integration — Design Detail

**Principle:** AI drafts, human decides. Every AI output is advisory and shown alongside its source data.

| AI touchpoint | What it does | Tier | Build approach |
|---|---|---|---|
| Certificate extraction | Reads uploaded PDF/image, returns structured JSON (name, cert name, provider, date, score, cert ID) | P0 | Single multimodal LLM call with the document as input |
| Cross-check / match confidence | Compares extracted fields to request fields, returns confidence % + discrepancy list | P0 | Same or chained LLM call |
| Manager recommendation | One-line Approve/Review/Reject + reason, combining certificate match + employee history | P1 | Chained call using US-8 context as additional input |
| Duplicate file hash check | Flags reused certificate files | P1 | SHA-256 comparison — not AI, deterministic |
| Chat assistant / skill-gap narrative | Free-form Q&A / written summaries | P2 | Stretch only |

**Guardrails:** AI never auto-approves/rejects; low-confidence or failed extraction → "Needs Manual Review," never silent pass-through; every AI-influenced decision is logged in the audit trail with the AI confidence score captured for traceability.

---

## 7. Data Model — Final (for architecture/ER generation)

### 7.1 Entity-Relationship Summary
- `User` 1—* `CertificationRequest` (as employee) ; `User` 1—* `CertificationRequest` (as decided_by, manager)
- `User` *—* `Skill` via `UserSkill`
- `User` 1—* `UserCertification` (certifications already held, independent of requests)
- `User` (manager) 1—* `TeamBudget`
- `CertificationRequest` 1—1 `ReimbursementClaim`
- `ReimbursementClaim` 1—1 `AIVerificationResult`
- `CertificationRequest` 1—* `AuditLog`
- `JobRoleCertificationSuggestion` is a standalone reference/lookup table keyed by `job_role` (no FK to `User`; joined at query time on `User.job_role`)

### 7.2 Entities

**User**
`id, name, email, app_role [EMPLOYEE|MANAGER|ADMIN], job_role [BACKEND_DEVELOPER|FRONTEND_DEVELOPER|DEVOPS_ENGINEER|AI_ML_ENGINEER|DATA_ENGINEER], manager_id (FK→User, nullable), department`

**Skill**
`id, name, category`

**UserSkill** (join table)
`id, user_id (FK→User), skill_id (FK→Skill), proficiency [BEGINNER|INTERMEDIATE|ADVANCED] (optional)`

**UserCertification** (pre-existing credentials, seeded — NOT tied to the request workflow)
`id, user_id (FK→User), cert_name, provider, obtained_date, expiry_date (nullable)`

**JobRoleCertificationSuggestion** (static reference/lookup table, seeded once)
`id, job_role, suggested_cert_name, provider, related_skill, priority`

**CertificationRequest**
`id, employee_id (FK→User), cert_name, provider, justification, exam_cost_estimate, target_date, skill_tag, status [PENDING|APPROVED|REJECTED], submitted_at, decided_at, decided_by (FK→User), decision_comment, completion_status [NOT_STARTED|IN_PROGRESS|COMPLETED], result [PASS|FAIL], score, actual_completion_date, expiry_date`

**ReimbursementClaim**
`id, request_id (FK→CertificationRequest), certificate_file_url, certificate_file_hash, claimed_amount, reimbursement_status [NOT_SUBMITTED|PENDING_REVIEW|REIMBURSED|REJECTED], reviewed_by (FK→User), reviewed_at, review_comment`

**AIVerificationResult**
`id, reimbursement_claim_id (FK→ReimbursementClaim), extracted_json, confidence_score, discrepancies (json), ai_recommendation [APPROVE|REVIEW|REJECT], ai_reason_text, created_at`

**AuditLog**
`id, request_id (FK→CertificationRequest), actor_id (FK→User, nullable — null/system for AI-generated entries), action [SUBMITTED|APPROVED|REJECTED|COMMENTED|PROGRESS_UPDATED|COMPLETED|AI_VERIFIED|REIMBURSEMENT_APPROVED|REIMBURSEMENT_REJECTED], old_status, new_status, comment, created_at`

**TeamBudget**
`id, manager_id (FK→User), period, allocated_amount, period_start, period_end`

---

## 8. API Surface — Final

```
POST   /api/auth/login

POST   /api/requests
GET    /api/requests/me
GET    /api/requests/team
GET    /api/requests/:id
PATCH  /api/requests/:id/decision
PATCH  /api/requests/:id/progress
GET    /api/requests/:id/employee-context
GET    /api/team/budget
GET    /api/team/budget/by-employee

POST   /api/requests/:id/reimbursement
POST   /api/requests/:id/reimbursement/verify
GET    /api/requests/:id/reimbursement
PATCH  /api/requests/:id/reimbursement/decision

GET    /api/users/me/skills
GET    /api/users/me/certifications
GET    /api/users/me/suggested-certifications

GET    /api/admin/requests
GET    /api/admin/analytics/summary
GET    /api/admin/analytics/skills
GET    /api/admin/analytics/teams
```

---

## 9. UX / Screens — Final

1. Login/Role select
2. **Employee Dashboard** — portfolio + summary stats + **"Suggested for your role" panel** + New Request
3. New Request Form (pre-fillable from a suggestion click)
4. Completion & Reimbursement Submission
5. Manager Queue
6. Manager Decision View — employee context panel + team budget indicator
7. Reimbursement Review — AI data vs request data, confidence badge, discrepancies, recommendation banner
8. Manager Team Budget Dashboard — per-employee breakdown
9. Request Detail — full audit timeline
10. Admin Dashboard — spend, realized vs wasted, approval rate, **skill coverage by job_role vs suggested list**

---

## 10. Non-Functional Requirements
- Server-side enforcement of all state transitions and role-based access.
- AI calls fail gracefully → "Needs Manual Review," never a crash or blank result.
- File upload: PDF/image, reasonable size cap (e.g., 5MB).

---

## 11. Build Order by Priority Tier

Finish each tier completely before starting the next.

### Tier P0 (target: hours 0–3.5) — complete, demoable product
1. Data model + seed data (see Appendix A) — users across job roles, skills, existing certifications, requests across every status, one reimbursement claim, one team budget
2. Employee: submit request, portfolio view
3. Manager: queue, approve/reject, employee context panel
4. Employee: mark completion, upload certificate, submit reimbursement claim
5. AI extraction + cross-check on upload
6. Manager: reimbursement review screen
7. Audit log wired through all of the above
8. Admin: realized vs wasted spend + core analytics

### Tier P1 (hours 3.5–4.5, only if P0 fully works)
9. AI recommendation line on reimbursement review
10. Manager team budget dashboard
11. Amount-mismatch and date-consistency flags
12. Duplicate certificate file hash check
13. **Suggested certifications panel (US-14)**

### Tier P2 (only with time to spare)
14. Certificate expiry/renewal flag
15. Bonus items from §4.8

---

## 12. Risks & Assumptions

- Completion is self-reported; AI verifies plausibility against the document, not against the certification provider directly.
- "Reimbursement" records a decision/status, not an executed payment.
- `JobRoleCertificationSuggestion` is static/seeded for MVP — no admin UI to manage it.
- **Largest risk remains scope size** — §11's tiers exist so a P0-only build is still a complete, coherent demo.
- AI extraction quality depends on document clarity — demo with clean sample certificates.

---

## 13. Definition of Done (for demo)

**P0:** Request → approval (with financial context) → completion → certificate upload → AI extraction/match → reimbursement decision, full audit trail, Admin realized-vs-wasted dashboard.

**P1:** AI recommendation line, team budget dashboard, mismatch/duplicate flags, suggested-certifications panel.

**P2:** Expiry flag, any bonus item.

---

## Appendix A — Seed / Reference Data (for dev + architecture generation)

**Seed Users**

| Name | app_role | job_role | Reports to |
|---|---|---|---|
| Admin User | ADMIN | — | — |
| Rohan Verma | MANAGER | — | — |
| Neha Kulkarni | MANAGER | — | — |
| Priya Sharma | EMPLOYEE | BACKEND_DEVELOPER | Rohan Verma |
| Arjun Mehta | EMPLOYEE | DEVOPS_ENGINEER | Rohan Verma |
| Sara Iqbal | EMPLOYEE | AI_ML_ENGINEER | Rohan Verma |
| Kunal Bose | EMPLOYEE | FRONTEND_DEVELOPER | Neha Kulkarni |
| Divya Nair | EMPLOYEE | DATA_ENGINEER | Neha Kulkarni |

**Seed Skills (sample, by job_role via UserSkill)**

| job_role | Sample skills |
|---|---|
| BACKEND_DEVELOPER | Java, Spring Boot, SQL, REST APIs |
| DEVOPS_ENGINEER | Docker, Kubernetes, AWS, Terraform, CI/CD |
| AI_ML_ENGINEER | Python, TensorFlow, MLOps, NLP |
| FRONTEND_DEVELOPER | React, JavaScript, TypeScript, CSS |
| DATA_ENGINEER | Python, Spark, SQL, Airflow, ETL |

**JobRoleCertificationSuggestion (seeded, hardcoded reference table)**

| job_role | suggested_cert_name | provider |
|---|---|---|
| BACKEND_DEVELOPER | Oracle Certified Professional: Java SE | Oracle |
| BACKEND_DEVELOPER | Spring Professional Certification | VMware |
| DEVOPS_ENGINEER | AWS Certified DevOps Engineer – Professional | AWS |
| DEVOPS_ENGINEER | Certified Kubernetes Administrator (CKA) | CNCF |
| DEVOPS_ENGINEER | HashiCorp Certified: Terraform Associate | HashiCorp |
| AI_ML_ENGINEER | AWS Certified Machine Learning – Specialty | AWS |
| AI_ML_ENGINEER | TensorFlow Developer Certificate | Google |
| FRONTEND_DEVELOPER | Meta Front-End Developer Professional Certificate | Meta |
| DATA_ENGINEER | Google Professional Data Engineer | Google Cloud |
| DATA_ENGINEER | Databricks Certified Data Engineer Associate | Databricks |

**Seed CertificationRequests** — include at least one example in each of these states so every screen has data on first load: `PENDING`, `APPROVED (not started)`, `APPROVED + IN_PROGRESS`, `APPROVED + COMPLETED + reimbursement PENDING_REVIEW`, `APPROVED + COMPLETED + REIMBURSED`, `REJECTED`.

**Seed TeamBudget** — one row per manager for the current period, allocated amount high enough that at least one seeded request is close to the cap (to demo the budget-warning flag).
