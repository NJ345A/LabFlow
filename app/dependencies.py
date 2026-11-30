from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from .constants import PERMISSIONS, Role
from .database import get_db
from .models import User


class LoginRequired(Exception):
    """Raised by page routes; main.py turns it into a redirect to the login page."""


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    user_id = request.session.get("user_id")
    user = db.get(User, user_id) if user_id else None
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    return user


def page_user(request: Request, db: Session = Depends(get_db)) -> User:
    user_id = request.session.get("user_id")
    user = db.get(User, user_id) if user_id else None
    if user is None:
        raise LoginRequired()
    return user


def require_permission(permission: str):
    allowed = PERMISSIONS[permission]

    def checker(user: User = Depends(get_current_user)) -> User:
        if Role(user.role) not in allowed:
            raise HTTPException(status.HTTP_403_FORBIDDEN,
                                f"Role '{user.role}' may not {permission}")
        return user

    return checker