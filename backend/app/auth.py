from typing import Optional
from fastapi import Depends, HTTPException, Header
from sqlalchemy.orm import Session
from .database import get_db
from .models import User, AppRole
from .crud import get_user_by_id


def get_current_user(
    x_user_id: Optional[int] = Header(None, alias="X-User-Id"),
    db: Session = Depends(get_db),
) -> User:
    if x_user_id is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    user = get_user_by_id(db, x_user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid user")
    return user


def require_role(*roles):
    """Accept AppRole enum instances or plain strings like 'EMPLOYEE'."""
    role_values = {r.value if isinstance(r, AppRole) else r for r in roles}

    def dep(current_user: User = Depends(get_current_user)) -> User:
        if current_user.app_role not in role_values:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user
    return Depends(dep)
