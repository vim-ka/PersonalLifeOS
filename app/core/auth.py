"""Authentication dependencies for FastAPI routes."""

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User


class LoginRequired(Exception):
    """Raised when a page route requires login."""
    pass


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Dependency for API routes — returns 401 if not authenticated."""
    from fastapi import HTTPException

    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


def require_login(request: Request, db: Session = Depends(get_db)) -> User:
    """Dependency for page routes — redirects to /login if not authenticated."""
    user_id = request.session.get("user_id")
    if not user_id:
        raise LoginRequired()
    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise LoginRequired()
    return user
