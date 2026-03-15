"""Settings API: password change, sync config."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.services.auth_service import hash_password, verify_password

router = APIRouter(prefix="/api/settings", tags=["settings"])


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str


class UserUpdateRequest(BaseModel):
    username: str | None = None
    email: str | None = None


@router.put("/password")
def change_password(
    data: PasswordChangeRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect")
    if len(data.new_password) < 4:
        raise HTTPException(400, "New password must be at least 4 characters")
    user.password_hash = hash_password(data.new_password)
    db.commit()
    return {"ok": True}


@router.put("/profile")
def update_profile(
    data: UserUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if data.username:
        user.username = data.username
    if data.email:
        user.email = data.email
    db.commit()
    db.refresh(user)
    return {"ok": True, "username": user.username, "email": user.email}
