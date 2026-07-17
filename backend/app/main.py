from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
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
)
from .crud import (
    get_user_by_email,
    create_request, get_requests_by_employee, get_request_by_id, update_progress,
    get_user_certifications, get_suggested_certifications,
)
from .auth import get_current_user, require_role
from .seed import seed_all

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


@app.get("/api/requests/me", response_model=list[RequestResponse])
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
