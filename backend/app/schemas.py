from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, EmailStr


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
