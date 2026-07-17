import hashlib
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import os

from .database import engine, Base, get_db, SessionLocal
from .models import User
from .schemas import (
    LoginRequest, UserResponse,
    RequestCreate, RequestResponse, ProgressUpdate,
    UserCertificationResponse, SuggestionResponse,
    RequestDetailResponse, DecisionUpdate, EmployeeContextResponse,
    AuditLogResponse,
    ReimbursementResponse, ReimbursementDetailResponse,
    AIVerificationResultResponse, ReimbursementDecision,
    AnalyticsSummaryResponse, SkillCoverageRow, TeamAnalyticsRow,
    UserROIRow, MonthlyTrendRow, ManagerTeamAnalytics, UserPersonalAnalytics,
)
from .crud import (
    get_user_by_email,
    create_request, get_requests_by_employee, get_request_by_id, update_progress,
    get_user_certifications, get_suggested_certifications,
    get_requests_by_team, decide_request, get_request_with_access_check, get_employee_context,
    create_reimbursement, get_reimbursement_by_request, save_ai_result, decide_reimbursement,
    get_all_requests, get_analytics_summary, get_skill_coverage, get_team_analytics,
    get_user_roi, get_monthly_trends, get_manager_team_analytics, get_user_personal_analytics,
)
from .auth import get_current_user, require_role
from .seed import seed_all
from . import ai as ai_module

os.makedirs("uploads", exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_all(db)
    finally:
        db.close()
    yield


app = FastAPI(title="Certificate Manager API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


# ---------------------------------------------------------------------------
# Auth routes
# ---------------------------------------------------------------------------

@app.post("/api/auth/login", response_model=UserResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = get_user_by_email(db, str(body.email))
    if not user:
        raise HTTPException(status_code=404, detail="User not found. Check the email and try again.")
    return user


@app.get("/api/auth/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return current_user


# ---------------------------------------------------------------------------
# Certification request routes
# ---------------------------------------------------------------------------

@app.post("/api/requests", response_model=RequestResponse, status_code=201)
def submit_request(
    body: RequestCreate,
    current_user: User = require_role("EMPLOYEE"),
    db: Session = Depends(get_db),
):
    return create_request(db, current_user.id, body)


@app.get("/api/requests/me", response_model=list[RequestDetailResponse])
def my_requests(
    current_user: User = require_role("EMPLOYEE"),
    db: Session = Depends(get_db),
):
    return get_requests_by_employee(db, current_user.id)


@app.patch("/api/requests/{request_id}/progress", response_model=RequestResponse)
def progress_update(
    request_id: int,
    body: ProgressUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = get_request_by_id(db, request_id)
    if not req:
        raise HTTPException(status_code=404, detail="Request not found.")
    if req.employee_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only update progress on your own requests.")
    if req.status != "APPROVED":
        raise HTTPException(status_code=400, detail="Progress can only be updated on approved requests.")
    return update_progress(db, req, body)


# ---------------------------------------------------------------------------
# User profile routes
# ---------------------------------------------------------------------------

@app.get("/api/users/me/certifications", response_model=list[UserCertificationResponse])
def my_certifications(
    current_user: User = require_role("EMPLOYEE"),
    db: Session = Depends(get_db),
):
    return get_user_certifications(db, current_user.id)


@app.get("/api/users/me/suggested-certifications", response_model=list[SuggestionResponse])
def suggested_certifications(
    current_user: User = require_role("EMPLOYEE"),
    db: Session = Depends(get_db),
):
    if not current_user.job_role:
        return []
    return get_suggested_certifications(db, current_user.job_role, current_user.id)


# ---------------------------------------------------------------------------
# Manager decision routes
# ---------------------------------------------------------------------------

@app.get("/api/requests/team", response_model=list[RequestDetailResponse])
def team_requests(
    current_user: User = require_role("MANAGER"),
    db: Session = Depends(get_db),
):
    return get_requests_by_team(db, current_user.id)


@app.get("/api/requests/{request_id}", response_model=RequestDetailResponse)
def request_detail(
    request_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_request_with_access_check(db, request_id, current_user.id, current_user.app_role)


@app.patch("/api/requests/{request_id}/decision", response_model=RequestResponse)
def decision(
    request_id: int,
    body: DecisionUpdate,
    current_user: User = require_role("MANAGER"),
    db: Session = Depends(get_db),
):
    req = get_request_by_id(db, request_id)
    if not req:
        raise HTTPException(status_code=404, detail="Request not found.")
    if req.status != "PENDING":
        raise HTTPException(status_code=409, detail="This request has already been decided.")
    return decide_request(db, req, body, current_user.id)


@app.get("/api/requests/{request_id}/employee-context", response_model=EmployeeContextResponse)
def employee_context(
    request_id: int,
    current_user: User = require_role("MANAGER"),
    db: Session = Depends(get_db),
):
    req = get_request_by_id(db, request_id)
    if not req:
        raise HTTPException(status_code=404, detail="Request not found.")
    return get_employee_context(db, req.employee_id)


# ---------------------------------------------------------------------------
# Reimbursement routes
# ---------------------------------------------------------------------------

@app.post("/api/requests/{request_id}/reimbursement", response_model=ReimbursementResponse, status_code=201)
async def upload_reimbursement(
    request_id: int,
    file: UploadFile = File(...),
    claimed_amount: float = Form(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = get_request_by_id(db, request_id)
    if not req:
        raise HTTPException(status_code=404, detail="Request not found.")
    if req.employee_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only submit reimbursement for your own requests.")
    if req.status != "APPROVED" or req.completion_status != "COMPLETED":
        raise HTTPException(status_code=400, detail="Request must be completed before submitting a reimbursement claim.")
    if get_reimbursement_by_request(db, request_id):
        raise HTTPException(status_code=409, detail="A reimbursement claim has already been submitted for this request.")

    contents = await file.read()
    file_hash = hashlib.sha256(contents).hexdigest()
    ext = os.path.splitext(file.filename or "cert")[1] or ".bin"
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join("uploads", filename)
    with open(filepath, "wb") as f:
        f.write(contents)

    claim = create_reimbursement(db, req, f"/uploads/{filename}", file_hash, claimed_amount)
    employee = db.query(User).filter(User.id == req.employee_id).first()
    result = ai_module.extract_and_verify(
        file_path=filepath,
        cert_name=req.cert_name,
        provider=req.provider,
        employee_name=employee.name if employee else "",
        score=req.score,
    )
    save_ai_result(db, claim, result)
    return claim


@app.post("/api/requests/{request_id}/reimbursement/verify", response_model=AIVerificationResultResponse)
def verify_reimbursement(
    request_id: int,
    current_user: User = require_role("MANAGER"),
    db: Session = Depends(get_db),
):
    req = get_request_by_id(db, request_id)
    if not req:
        raise HTTPException(status_code=404, detail="Request not found.")
    claim = get_reimbursement_by_request(db, request_id)
    if not claim:
        raise HTTPException(status_code=404, detail="No reimbursement claim found for this request.")

    employee = db.query(User).filter(User.id == req.employee_id).first()
    file_path = claim.certificate_file_url.lstrip("/")  # strip leading /

    result = ai_module.extract_and_verify(
        file_path=file_path,
        cert_name=req.cert_name,
        provider=req.provider,
        employee_name=employee.name if employee else "",
        score=req.score,
    )
    return save_ai_result(db, claim, result)


@app.get("/api/requests/{request_id}/reimbursement", response_model=ReimbursementDetailResponse)
def get_reimbursement(
    request_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = get_request_by_id(db, request_id)
    if not req:
        raise HTTPException(status_code=404, detail="Request not found.")
    if current_user.app_role == "EMPLOYEE" and req.employee_id != current_user.id:
        raise HTTPException(status_code=403, detail="You do not have access to this request.")
    claim = get_reimbursement_by_request(db, request_id)
    if not claim:
        raise HTTPException(status_code=404, detail="No reimbursement claim found for this request.")
    return claim


@app.patch("/api/requests/{request_id}/reimbursement/decision", response_model=ReimbursementResponse)
def reimbursement_decision(
    request_id: int,
    body: ReimbursementDecision,
    current_user: User = require_role("MANAGER"),
    db: Session = Depends(get_db),
):
    req = get_request_by_id(db, request_id)
    if not req:
        raise HTTPException(status_code=404, detail="Request not found.")
    claim = get_reimbursement_by_request(db, request_id)
    if not claim:
        raise HTTPException(status_code=404, detail="No reimbursement claim found for this request.")
    return decide_reimbursement(db, claim, body, current_user.id)


# ---------------------------------------------------------------------------
# Admin analytics routes
# ---------------------------------------------------------------------------

@app.get("/api/admin/requests", response_model=list[RequestDetailResponse])
def admin_all_requests(
    current_user: User = require_role("ADMIN"),
    db: Session = Depends(get_db),
):
    return get_all_requests(db)


@app.get("/api/admin/analytics/summary", response_model=AnalyticsSummaryResponse)
def admin_summary(
    current_user: User = require_role("ADMIN"),
    db: Session = Depends(get_db),
):
    return get_analytics_summary(db)


@app.get("/api/admin/analytics/skills", response_model=list[SkillCoverageRow])
def admin_skills(
    current_user: User = require_role("ADMIN"),
    db: Session = Depends(get_db),
):
    return get_skill_coverage(db)


@app.get("/api/admin/analytics/teams", response_model=list[TeamAnalyticsRow])
def admin_teams(
    current_user: User = require_role("ADMIN"),
    db: Session = Depends(get_db),
):
    return get_team_analytics(db)


@app.get("/api/admin/analytics/users", response_model=list[UserROIRow])
def admin_users(
    current_user: User = require_role("ADMIN"),
    db: Session = Depends(get_db),
):
    return get_user_roi(db)


@app.get("/api/admin/analytics/trends", response_model=list[MonthlyTrendRow])
def admin_trends(
    current_user: User = require_role("ADMIN"),
    db: Session = Depends(get_db),
):
    return get_monthly_trends(db)


@app.get("/api/manager/analytics", response_model=ManagerTeamAnalytics)
def manager_analytics(
    current_user: User = require_role("MANAGER"),
    db: Session = Depends(get_db),
):
    return get_manager_team_analytics(db, current_user.id)


@app.get("/api/users/me/analytics", response_model=UserPersonalAnalytics)
def personal_analytics(
    current_user: User = require_role("EMPLOYEE"),
    db: Session = Depends(get_db),
):
    return get_user_personal_analytics(db, current_user.id)
