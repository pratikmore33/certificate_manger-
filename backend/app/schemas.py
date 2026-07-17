from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator


class LoginRequest(BaseModel):
    email: EmailStr


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    app_role: str
    job_role: Optional[str] = None
    manager_id: Optional[int] = None
    department: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Certification Requests ──────────────────────────────────────────────────

class RequestCreate(BaseModel):
    cert_name: str
    provider: str
    justification: str
    exam_cost_estimate: float
    target_date: date
    skill_tag: Optional[str] = None

    @field_validator('cert_name', 'provider')
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('must not be empty')
        return v.strip()

    @field_validator('justification')
    @classmethod
    def min_justification(cls, v: str) -> str:
        if len(v.strip()) < 10:
            raise ValueError('must be at least 10 characters')
        return v.strip()

    @field_validator('exam_cost_estimate')
    @classmethod
    def positive_cost(cls, v: float) -> float:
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
    skill_tag: Optional[str] = None
    status: str
    submitted_at: datetime
    decided_at: Optional[datetime] = None
    decided_by: Optional[int] = None
    decision_comment: Optional[str] = None
    completion_status: str
    result: Optional[str] = None
    score: Optional[float] = None
    actual_completion_date: Optional[date] = None
    expiry_date: Optional[date] = None

    model_config = {"from_attributes": True}


class ProgressUpdate(BaseModel):
    completion_status: str
    result: Optional[str] = None
    score: Optional[float] = None
    actual_completion_date: Optional[date] = None


# ── User Profile ────────────────────────────────────────────────────────────

class UserCertificationResponse(BaseModel):
    id: int
    cert_name: str
    provider: str
    obtained_date: date
    expiry_date: Optional[date] = None

    model_config = {"from_attributes": True}


class SuggestionResponse(BaseModel):
    id: int
    suggested_cert_name: str
    provider: str
    related_skill: Optional[str] = None
    priority: int
    already_held: bool

    model_config = {"from_attributes": True}


# ── Manager Decision ────────────────────────────────────────────────────────

class AuditLogResponse(BaseModel):
    id: int
    request_id: int
    actor_id: Optional[int] = None
    action: str
    old_status: Optional[str] = None
    new_status: Optional[str] = None
    comment: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ReimbursementResponse(BaseModel):
    id: int
    request_id: int
    certificate_file_url: str
    claimed_amount: float
    reimbursement_status: str
    reviewed_by: Optional[int] = None
    reviewed_at: Optional[datetime] = None
    review_comment: Optional[str] = None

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
    reimbursement_status: str
    review_comment: str

    @field_validator('reimbursement_status')
    @classmethod
    def valid_reimb_status(cls, v: str) -> str:
        if v not in ('REIMBURSED', 'REJECTED'):
            raise ValueError('must be REIMBURSED or REJECTED')
        return v

    @field_validator('review_comment')
    @classmethod
    def comment_required(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('review_comment is required')
        return v.strip()


class RequestDetailResponse(RequestResponse):
    employee: UserResponse
    audit_logs: list[AuditLogResponse]
    reimbursement: Optional[ReimbursementResponse] = None


class DecisionUpdate(BaseModel):
    status: str
    decision_comment: str

    @field_validator('decision_comment')
    @classmethod
    def comment_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('decision_comment is required')
        return v.strip()

    @field_validator('status')
    @classmethod
    def valid_status(cls, v: str) -> str:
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


# ── Admin Analytics ──────────────────────────────────────────────────────────

class AnalyticsSummaryResponse(BaseModel):
    total_requests: int
    pending: int
    approved: int
    rejected: int
    completed: int
    reimbursed: int
    approval_rate: float
    total_estimated_spend: float
    total_reimbursed: float
    wasted_spend: float


class SkillCoverageRow(BaseModel):
    skill_tag: str
    request_count: int
    approved_count: int
    completed_count: int


class TeamAnalyticsRow(BaseModel):
    job_role: str
    employee_count: int
    total_requests: int
    pending: int
    approved: int
    rejected: int
    completed: int
    total_estimated_spend: float
    total_reimbursed: float
    wasted_spend: float
    approval_rate: float
    completion_rate: float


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
    completion_rate: float
    roi_score: float


class MonthlyTrendRow(BaseModel):
    month: str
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
