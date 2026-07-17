from __future__ import annotations
from datetime import datetime, date, timezone
from enum import Enum
from typing import Optional, List
from sqlalchemy import String, Integer, Float, Boolean, Date, DateTime, ForeignKey, Text, JSON, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class AppRole(str, Enum):
    EMPLOYEE = "EMPLOYEE"
    MANAGER = "MANAGER"
    ADMIN = "ADMIN"


class JobRole(str, Enum):
    BACKEND_DEVELOPER = "BACKEND_DEVELOPER"
    FRONTEND_DEVELOPER = "FRONTEND_DEVELOPER"
    DEVOPS_ENGINEER = "DEVOPS_ENGINEER"
    AI_ML_ENGINEER = "AI_ML_ENGINEER"
    DATA_ENGINEER = "DATA_ENGINEER"


class Proficiency(str, Enum):
    BEGINNER = "BEGINNER"
    INTERMEDIATE = "INTERMEDIATE"
    ADVANCED = "ADVANCED"


class RequestStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class CompletionStatus(str, Enum):
    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"


class ExamResult(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"


class ReimbursementStatus(str, Enum):
    NOT_SUBMITTED = "NOT_SUBMITTED"
    PENDING_REVIEW = "PENDING_REVIEW"
    REIMBURSED = "REIMBURSED"
    REJECTED = "REJECTED"


class AuditAction(str, Enum):
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    COMMENTED = "COMMENTED"
    PROGRESS_UPDATED = "PROGRESS_UPDATED"
    COMPLETED = "COMPLETED"
    AI_VERIFIED = "AI_VERIFIED"
    REIMBURSEMENT_SUBMITTED = "REIMBURSEMENT_SUBMITTED"
    REIMBURSEMENT_APPROVED = "REIMBURSEMENT_APPROVED"
    REIMBURSEMENT_REJECTED = "REIMBURSEMENT_REJECTED"


class AIRecommendation(str, Enum):
    APPROVE = "APPROVE"
    REVIEW = "REVIEW"
    REJECT = "REJECT"


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    app_role: Mapped[str] = mapped_column(String(50), nullable=False)
    job_role: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    manager_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    department: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    manager: Mapped[Optional["User"]] = relationship("User", remote_side="User.id", foreign_keys=[manager_id])
    skills: Mapped[List["UserSkill"]] = relationship("UserSkill", back_populates="user")
    certifications: Mapped[List["UserCertification"]] = relationship("UserCertification", back_populates="user")
    requests: Mapped[List["CertificationRequest"]] = relationship(
        "CertificationRequest", back_populates="employee", foreign_keys="CertificationRequest.employee_id"
    )
    decisions: Mapped[List["CertificationRequest"]] = relationship(
        "CertificationRequest", back_populates="decided_by_user", foreign_keys="CertificationRequest.decided_by"
    )
    budgets: Mapped[List["TeamBudget"]] = relationship("TeamBudget", back_populates="manager")


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)

    user_skills: Mapped[List["UserSkill"]] = relationship("UserSkill", back_populates="skill")


class UserSkill(Base):
    __tablename__ = "user_skills"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id"), nullable=False)
    proficiency: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="skills")
    skill: Mapped["Skill"] = relationship("Skill", back_populates="user_skills")


class UserCertification(Base):
    __tablename__ = "user_certifications"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    cert_name: Mapped[str] = mapped_column(String(255), nullable=False)
    provider: Mapped[str] = mapped_column(String(255), nullable=False)
    obtained_date: Mapped[date] = mapped_column(Date, nullable=False)
    expiry_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="certifications")


class JobRoleCertificationSuggestion(Base):
    __tablename__ = "job_role_cert_suggestions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    job_role: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    suggested_cert_name: Mapped[str] = mapped_column(String(255), nullable=False)
    provider: Mapped[str] = mapped_column(String(255), nullable=False)
    related_skill: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    priority: Mapped[int] = mapped_column(Integer, default=1)


class CertificationRequest(Base):
    __tablename__ = "certification_requests"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    cert_name: Mapped[str] = mapped_column(String(255), nullable=False)
    provider: Mapped[str] = mapped_column(String(255), nullable=False)
    justification: Mapped[str] = mapped_column(Text, nullable=False)
    exam_cost_estimate: Mapped[float] = mapped_column(Float, nullable=False)
    target_date: Mapped[date] = mapped_column(Date, nullable=False)
    skill_tag: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default=RequestStatus.PENDING, nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    decided_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    decision_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    completion_status: Mapped[str] = mapped_column(String(50), default=CompletionStatus.NOT_STARTED, nullable=False)
    result: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    actual_completion_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    employee: Mapped["User"] = relationship("User", back_populates="requests", foreign_keys=[employee_id])
    decided_by_user: Mapped[Optional["User"]] = relationship("User", back_populates="decisions", foreign_keys=[decided_by])
    reimbursement: Mapped[Optional["ReimbursementClaim"]] = relationship("ReimbursementClaim", back_populates="request", uselist=False)
    audit_logs: Mapped[List["AuditLog"]] = relationship("AuditLog", back_populates="request", order_by="AuditLog.created_at")


class ReimbursementClaim(Base):
    __tablename__ = "reimbursement_claims"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("certification_requests.id"), unique=True, nullable=False)
    certificate_file_url: Mapped[str] = mapped_column(String(500), nullable=False)
    certificate_file_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    claimed_amount: Mapped[float] = mapped_column(Float, nullable=False)
    reimbursement_status: Mapped[str] = mapped_column(String(50), default=ReimbursementStatus.PENDING_REVIEW, nullable=False)
    reviewed_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    review_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    request: Mapped["CertificationRequest"] = relationship("CertificationRequest", back_populates="reimbursement")
    ai_result: Mapped[Optional["AIVerificationResult"]] = relationship("AIVerificationResult", back_populates="claim", uselist=False)
    reviewer: Mapped[Optional["User"]] = relationship("User", foreign_keys=[reviewed_by])


class AIVerificationResult(Base):
    __tablename__ = "ai_verification_results"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    reimbursement_claim_id: Mapped[int] = mapped_column(ForeignKey("reimbursement_claims.id"), unique=True, nullable=False)
    extracted_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    discrepancies: Mapped[list] = mapped_column(JSON, nullable=False)
    ai_recommendation: Mapped[str] = mapped_column(String(20), nullable=False)
    ai_reason_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    claim: Mapped["ReimbursementClaim"] = relationship("ReimbursementClaim", back_populates="ai_result")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("certification_requests.id"), nullable=False)
    actor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    old_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    new_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    request: Mapped["CertificationRequest"] = relationship("CertificationRequest", back_populates="audit_logs")
    actor: Mapped[Optional["User"]] = relationship("User", foreign_keys=[actor_id])


class TeamBudget(Base):
    __tablename__ = "team_budgets"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    manager_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    period: Mapped[str] = mapped_column(String(20), nullable=False)
    allocated_amount: Mapped[float] = mapped_column(Float, nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)

    manager: Mapped["User"] = relationship("User", back_populates="budgets")
