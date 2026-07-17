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
