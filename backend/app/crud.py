from datetime import datetime, timezone
from typing import Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session
from .models import User, CertificationRequest, UserCertification, JobRoleCertificationSuggestion, ReimbursementClaim, AIVerificationResult, AuditLog, RequestStatus, AuditAction, ReimbursementStatus
from .schemas import RequestCreate, ProgressUpdate, DecisionUpdate, ReimbursementDecision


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


# ── Reimbursement ────────────────────────────────────────────────────────────

def create_reimbursement(
    db: Session,
    req: CertificationRequest,
    file_url: str,
    file_hash: str,
    claimed_amount: float,
) -> ReimbursementClaim:
    claim = ReimbursementClaim(
        request_id=req.id,
        certificate_file_url=file_url,
        certificate_file_hash=file_hash,
        claimed_amount=claimed_amount,
        reimbursement_status=ReimbursementStatus.PENDING_REVIEW.value,
    )
    db.add(claim)
    db.flush()
    db.add(AuditLog(
        request_id=req.id,
        actor_id=req.employee_id,
        action=AuditAction.REIMBURSEMENT_SUBMITTED.value,
        new_status=ReimbursementStatus.PENDING_REVIEW.value,
    ))
    db.commit()
    db.refresh(claim)
    return claim


def get_reimbursement_by_request(db: Session, request_id: int) -> Optional[ReimbursementClaim]:
    return db.query(ReimbursementClaim).filter(ReimbursementClaim.request_id == request_id).first()


def save_ai_result(db: Session, claim: ReimbursementClaim, result: dict) -> AIVerificationResult:
    ai = (
        db.query(AIVerificationResult)
        .filter(AIVerificationResult.reimbursement_claim_id == claim.id)
        .first()
    )
    if ai is None:
        ai = AIVerificationResult(reimbursement_claim_id=claim.id)
        db.add(ai)

    ai.extracted_json = result.get("extracted", {})
    ai.confidence_score = result.get("confidence_score", 0.0)
    ai.discrepancies = result.get("discrepancies", [])
    ai.ai_recommendation = result.get("recommendation", "REVIEW")
    ai.ai_reason_text = result.get("reason", "")
    db.flush()

    req_id = claim.request_id
    db.add(AuditLog(
        request_id=req_id,
        actor_id=None,
        action=AuditAction.AI_VERIFIED.value,
        comment=f"Confidence: {result.get('confidence_score', 0.0):.0%} — {result.get('recommendation', 'REVIEW')}",
    ))
    db.commit()
    db.refresh(ai)
    return ai


def decide_reimbursement(
    db: Session,
    claim: ReimbursementClaim,
    data: ReimbursementDecision,
    manager_id: int,
) -> ReimbursementClaim:
    claim.reimbursement_status = data.reimbursement_status
    claim.reviewed_by = manager_id
    claim.reviewed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    claim.review_comment = data.review_comment

    action = (
        AuditAction.REIMBURSEMENT_APPROVED.value
        if data.reimbursement_status == ReimbursementStatus.REIMBURSED.value
        else AuditAction.REIMBURSEMENT_REJECTED.value
    )
    db.add(AuditLog(
        request_id=claim.request_id,
        actor_id=manager_id,
        action=action,
        new_status=data.reimbursement_status,
        comment=data.review_comment,
    ))
    db.commit()
    db.refresh(claim)
    return claim


# ── Admin Analytics ──────────────────────────────────────────────────────────

def get_all_requests(db: Session) -> list[CertificationRequest]:
    return (
        db.query(CertificationRequest)
        .order_by(CertificationRequest.submitted_at.desc())
        .all()
    )


def get_analytics_summary(db: Session) -> dict:
    requests = db.query(CertificationRequest).all()

    total = len(requests)
    pending = sum(1 for r in requests if r.status == "PENDING")
    approved = sum(1 for r in requests if r.status == "APPROVED")
    rejected = sum(1 for r in requests if r.status == "REJECTED")
    completed = sum(1 for r in requests if r.completion_status == "COMPLETED")

    decided = approved + rejected
    approval_rate = round(approved / decided, 4) if decided > 0 else 0.0

    total_estimated_spend = sum(r.exam_cost_estimate for r in requests if r.status == "APPROVED")
    wasted_spend = sum(r.exam_cost_estimate for r in requests if r.status == "REJECTED")

    reimbursed_claims = (
        db.query(ReimbursementClaim)
        .filter(ReimbursementClaim.reimbursement_status == ReimbursementStatus.REIMBURSED.value)
        .all()
    )
    reimbursed_count = len(reimbursed_claims)
    total_reimbursed = sum(c.claimed_amount for c in reimbursed_claims)

    return {
        "total_requests": total,
        "pending": pending,
        "approved": approved,
        "rejected": rejected,
        "completed": completed,
        "reimbursed": reimbursed_count,
        "approval_rate": approval_rate,
        "total_estimated_spend": total_estimated_spend,
        "total_reimbursed": total_reimbursed,
        "wasted_spend": wasted_spend,
    }


def get_skill_coverage(db: Session) -> list[dict]:
    rows = (
        db.query(CertificationRequest)
        .filter(CertificationRequest.skill_tag.isnot(None))
        .all()
    )
    coverage: dict[str, dict] = {}
    for r in rows:
        tag = r.skill_tag
        if tag not in coverage:
            coverage[tag] = {"skill_tag": tag, "request_count": 0, "approved_count": 0, "completed_count": 0}
        coverage[tag]["request_count"] += 1
        if r.status == "APPROVED":
            coverage[tag]["approved_count"] += 1
        if r.completion_status == "COMPLETED":
            coverage[tag]["completed_count"] += 1
    return sorted(coverage.values(), key=lambda x: x["request_count"], reverse=True)


def get_team_analytics(db: Session) -> list[dict]:
    requests = db.query(CertificationRequest).all()

    reimbursed_map: dict[int, float] = {
        c.request_id: c.claimed_amount
        for c in db.query(ReimbursementClaim).filter(
            ReimbursementClaim.reimbursement_status == ReimbursementStatus.REIMBURSED.value
        ).all()
    }

    analytics: dict[str, dict] = {}
    employee_sets: dict[str, set] = {}

    for r in requests:
        employee = db.query(User).filter(User.id == r.employee_id).first()
        job_role = (employee.job_role if employee and employee.job_role else "UNKNOWN")

        if job_role not in analytics:
            analytics[job_role] = {
                "job_role": job_role,
                "employee_count": 0,
                "total_requests": 0,
                "pending": 0,
                "approved": 0,
                "rejected": 0,
                "completed": 0,
                "total_estimated_spend": 0.0,
                "total_reimbursed": 0.0,
                "wasted_spend": 0.0,
                "approval_rate": 0.0,
                "completion_rate": 0.0,
            }
            employee_sets[job_role] = set()

        employee_sets[job_role].add(r.employee_id)
        a = analytics[job_role]
        a["total_requests"] += 1
        if r.status == "PENDING":
            a["pending"] += 1
        elif r.status == "APPROVED":
            a["approved"] += 1
            a["total_estimated_spend"] += r.exam_cost_estimate
        elif r.status == "REJECTED":
            a["rejected"] += 1
            a["wasted_spend"] += r.exam_cost_estimate
        if r.completion_status == "COMPLETED":
            a["completed"] += 1
        a["total_reimbursed"] += reimbursed_map.get(r.id, 0.0)

    for job_role, row in analytics.items():
        row["employee_count"] = len(employee_sets[job_role])
        decided = row["approved"] + row["rejected"]
        row["approval_rate"] = round(row["approved"] / decided, 4) if decided else 0.0
        row["completion_rate"] = round(row["completed"] / row["approved"], 4) if row["approved"] else 0.0

    return sorted(analytics.values(), key=lambda x: x["total_requests"], reverse=True)


def _reimbursed_by_request(db: Session) -> dict[int, float]:
    return {
        claim.request_id: claim.claimed_amount
        for claim in db.query(ReimbursementClaim).filter(
            ReimbursementClaim.reimbursement_status == ReimbursementStatus.REIMBURSED.value
        ).all()
    }


def get_user_roi(db: Session) -> list[dict]:
    employees = db.query(User).filter(User.app_role == "EMPLOYEE").all()
    reimbursed_map = _reimbursed_by_request(db)
    rows = []

    for employee in employees:
        requests = get_requests_by_employee(db, employee.id)
        if not requests:
            continue
        approved = sum(1 for request in requests if request.status == "APPROVED")
        rejected = sum(1 for request in requests if request.status == "REJECTED")
        completed = sum(1 for request in requests if request.completion_status == "COMPLETED")
        total = len(requests)
        rows.append({
            "user_id": employee.id,
            "name": employee.name,
            "email": employee.email,
            "job_role": employee.job_role,
            "department": employee.department,
            "total_requests": total,
            "approved_count": approved,
            "rejected_count": rejected,
            "completed_count": completed,
            "total_invested": sum(
                request.exam_cost_estimate for request in requests if request.status == "APPROVED"
            ),
            "total_reimbursed": sum(reimbursed_map.get(request.id, 0.0) for request in requests),
            "completion_rate": round(completed / approved, 4) if approved else 0.0,
            "roi_score": round(completed / total, 4) if total else 0.0,
        })

    return sorted(rows, key=lambda row: row["total_invested"], reverse=True)


def get_monthly_trends(db: Session) -> list[dict]:
    now = datetime.now(timezone.utc)
    months = []
    year, month = now.year, now.month
    for _ in range(12):
        months.append((year, month))
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    months.reverse()

    buckets = {
        key: {
            "month": f"{key[0]:04d}-{key[1]:02d}",
            "submitted_count": 0,
            "approved_count": 0,
            "rejected_count": 0,
            "completed_count": 0,
            "total_estimated_spend": 0.0,
            "total_reimbursed": 0.0,
        }
        for key in months
    }
    reimbursed_map = _reimbursed_by_request(db)

    for request in db.query(CertificationRequest).all():
        key = (request.submitted_at.year, request.submitted_at.month)
        if key not in buckets:
            continue
        bucket = buckets[key]
        bucket["submitted_count"] += 1
        if request.status == "APPROVED":
            bucket["approved_count"] += 1
            bucket["total_estimated_spend"] += request.exam_cost_estimate
        elif request.status == "REJECTED":
            bucket["rejected_count"] += 1
        if request.completion_status == "COMPLETED":
            bucket["completed_count"] += 1
        bucket["total_reimbursed"] += reimbursed_map.get(request.id, 0.0)

    return [buckets[key] for key in months]


def get_manager_team_analytics(db: Session, manager_id: int) -> dict:
    members = db.query(User).filter(
        User.manager_id == manager_id,
        User.app_role == "EMPLOYEE",
    ).all()
    member_ids = [member.id for member in members]
    requests = (
        db.query(CertificationRequest)
        .filter(CertificationRequest.employee_id.in_(member_ids))
        .all()
        if member_ids else []
    )
    reimbursed_map = _reimbursed_by_request(db)
    by_member = {member.id: [] for member in members}
    for request in requests:
        by_member[request.employee_id].append(request)

    member_rows = []
    for member in members:
        member_requests = by_member[member.id]
        member_rows.append({
            "user_id": member.id,
            "name": member.name,
            "job_role": member.job_role,
            "request_count": len(member_requests),
            "completed_count": sum(
                1 for request in member_requests if request.completion_status == "COMPLETED"
            ),
            "total_invested": sum(
                request.exam_cost_estimate for request in member_requests if request.status == "APPROVED"
            ),
            "total_reimbursed": sum(reimbursed_map.get(request.id, 0.0) for request in member_requests),
        })

    approved = sum(1 for request in requests if request.status == "APPROVED")
    rejected = sum(1 for request in requests if request.status == "REJECTED")
    completed = sum(1 for request in requests if request.completion_status == "COMPLETED")
    decided = approved + rejected
    return {
        "team_size": len(members),
        "total_requests": len(requests),
        "pending": sum(1 for request in requests if request.status == "PENDING"),
        "approved": approved,
        "rejected": rejected,
        "completed": completed,
        "total_invested": sum(
            request.exam_cost_estimate for request in requests if request.status == "APPROVED"
        ),
        "total_reimbursed": sum(reimbursed_map.get(request.id, 0.0) for request in requests),
        "wasted_spend": sum(
            request.exam_cost_estimate for request in requests if request.status == "REJECTED"
        ),
        "approval_rate": round(approved / decided, 4) if decided else 0.0,
        "completion_rate": round(completed / approved, 4) if approved else 0.0,
        "members": member_rows,
    }


def get_user_personal_analytics(db: Session, user_id: int) -> dict:
    requests = get_requests_by_employee(db, user_id)
    reimbursed_map = _reimbursed_by_request(db)
    approved = sum(1 for request in requests if request.status == "APPROVED")
    rejected = sum(1 for request in requests if request.status == "REJECTED")
    completed = sum(1 for request in requests if request.completion_status == "COMPLETED")
    total = len(requests)
    return {
        "total_requests": total,
        "pending": sum(1 for request in requests if request.status == "PENDING"),
        "approved": approved,
        "rejected": rejected,
        "completed": completed,
        "total_invested": sum(
            request.exam_cost_estimate for request in requests if request.status == "APPROVED"
        ),
        "total_reimbursed": sum(reimbursed_map.get(request.id, 0.0) for request in requests),
        "completion_rate": round(completed / approved, 4) if approved else 0.0,
        "roi_score": round(completed / total, 4) if total else 0.0,
    }
