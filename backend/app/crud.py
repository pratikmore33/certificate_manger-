from datetime import datetime, timezone
from typing import Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session
from .models import User, CertificationRequest, UserCertification, JobRoleCertificationSuggestion, ReimbursementClaim, AuditLog, RequestStatus, AuditAction, ReimbursementStatus
from .schemas import RequestCreate, ProgressUpdate, DecisionUpdate


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()


# ── Certification Requests ──────────────────────────────────────────────────

def create_request(db: Session, employee_id: int, data: RequestCreate) -> CertificationRequest:
    duplicate = (
        db.query(CertificationRequest)
        .filter(
            CertificationRequest.employee_id == employee_id,
            CertificationRequest.cert_name.ilike(data.cert_name),
            CertificationRequest.status.in_([RequestStatus.PENDING.value, RequestStatus.APPROVED.value]),
        )
        .first()
    )
    if duplicate:
        raise HTTPException(409, "An active request for this certification already exists.")

    req = CertificationRequest(
        employee_id=employee_id,
        cert_name=data.cert_name,
        provider=data.provider,
        justification=data.justification,
        exam_cost_estimate=data.exam_cost_estimate,
        target_date=data.target_date,
        skill_tag=data.skill_tag,
    )
    db.add(req)
    db.flush()

    db.add(AuditLog(
        request_id=req.id,
        actor_id=employee_id,
        action=AuditAction.SUBMITTED.value,
        new_status=RequestStatus.PENDING.value,
    ))
    db.commit()
    db.refresh(req)
    return req


def get_requests_by_employee(db: Session, employee_id: int) -> list[CertificationRequest]:
    return (
        db.query(CertificationRequest)
        .filter(CertificationRequest.employee_id == employee_id)
        .order_by(CertificationRequest.submitted_at.desc())
        .all()
    )


def get_request_by_id(db: Session, request_id: int) -> Optional[CertificationRequest]:
    return db.query(CertificationRequest).filter(CertificationRequest.id == request_id).first()


def update_progress(db: Session, req: CertificationRequest, data: ProgressUpdate) -> CertificationRequest:
    old_status = req.completion_status
    req.completion_status = data.completion_status
    if data.result is not None:
        req.result = data.result
    if data.score is not None:
        req.score = data.score
    if data.actual_completion_date is not None:
        req.actual_completion_date = data.actual_completion_date

    db.add(AuditLog(
        request_id=req.id,
        actor_id=req.employee_id,
        action=AuditAction.PROGRESS_UPDATED.value,
        old_status=old_status,
        new_status=data.completion_status,
    ))
    db.commit()
    db.refresh(req)
    return req


# ── User Profile ────────────────────────────────────────────────────────────

def get_user_certifications(db: Session, user_id: int) -> list[UserCertification]:
    return db.query(UserCertification).filter(UserCertification.user_id == user_id).all()


def get_suggested_certifications(db: Session, job_role: str, user_id: int) -> list[dict]:
    suggestions = (
        db.query(JobRoleCertificationSuggestion)
        .filter(JobRoleCertificationSuggestion.job_role == job_role)
        .order_by(JobRoleCertificationSuggestion.priority)
        .all()
    )
    held_names = {
        uc.cert_name.lower()
        for uc in db.query(UserCertification).filter(UserCertification.user_id == user_id).all()
    }
    result = []
    for s in suggestions:
        result.append({
            "id": s.id,
            "suggested_cert_name": s.suggested_cert_name,
            "provider": s.provider,
            "related_skill": s.related_skill,
            "priority": s.priority,
            "already_held": s.suggested_cert_name.lower() in held_names,
        })
    return result


# ── Manager Decision ────────────────────────────────────────────────────────

def get_requests_by_team(db: Session, manager_id: int) -> list[CertificationRequest]:
    return (
        db.query(CertificationRequest)
        .join(User, CertificationRequest.employee_id == User.id)
        .filter(User.manager_id == manager_id)
        .order_by(CertificationRequest.submitted_at.desc())
        .all()
    )


def decide_request(db: Session, req: CertificationRequest, data: DecisionUpdate, manager_id: int) -> CertificationRequest:
    old_status = req.status
    req.status = data.status
    req.decided_at = datetime.now(timezone.utc).replace(tzinfo=None)
    req.decided_by = manager_id
    req.decision_comment = data.decision_comment

    action = AuditAction.APPROVED.value if data.status == "APPROVED" else AuditAction.REJECTED.value
    db.add(AuditLog(
        request_id=req.id,
        actor_id=manager_id,
        action=action,
        old_status=old_status,
        new_status=data.status,
        comment=data.decision_comment,
    ))
    db.commit()
    db.refresh(req)
    return req


def get_request_with_access_check(
    db: Session,
    request_id: int,
    user_id: int,
    app_role: str,
) -> CertificationRequest:
    req = db.query(CertificationRequest).filter(CertificationRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found.")
    if app_role == "ADMIN":
        return req
    if app_role == "EMPLOYEE":
        if req.employee_id != user_id:
            raise HTTPException(status_code=403, detail="You do not have access to this request.")
        return req
    if app_role == "MANAGER":
        employee = db.query(User).filter(User.id == req.employee_id).first()
        if not employee or employee.manager_id != user_id:
            raise HTTPException(status_code=403, detail="You do not have access to this request.")
        return req
    raise HTTPException(status_code=403, detail="You do not have access to this request.")


def get_employee_context(db: Session, employee_id: int) -> dict:
    employee = db.query(User).filter(User.id == employee_id).first()
    requests = (
        db.query(CertificationRequest)
        .filter(CertificationRequest.employee_id == employee_id)
        .order_by(CertificationRequest.submitted_at.desc())
        .all()
    )
    reimbursed = (
        db.query(ReimbursementClaim)
        .join(CertificationRequest, ReimbursementClaim.request_id == CertificationRequest.id)
        .filter(
            CertificationRequest.employee_id == employee_id,
            ReimbursementClaim.reimbursement_status == ReimbursementStatus.REIMBURSED.value,
        )
        .all()
    )
    return {
        "employee": employee,
        "requests": requests,
        "total_estimated_spend": sum(r.exam_cost_estimate for r in requests if r.status == "APPROVED"),
        "total_reimbursed": sum(c.claimed_amount for c in reimbursed),
        "completed_count": sum(1 for r in requests if r.completion_status == "COMPLETED"),
        "approved_count": sum(1 for r in requests if r.status == "APPROVED"),
        "rejected_count": sum(1 for r in requests if r.status == "REJECTED"),
    }
