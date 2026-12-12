from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import decode_token, get_client_ip, rate_limiter
from app.db.models import CandidateProfile, User
from app.db.session import get_db

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    payload = decode_token(credentials.credentials)
    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )
    if rate_limiter.is_revoked(payload.get("jti")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been logged out",
        )

    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == int(user_id)).first() if user_id else None
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    return user


def require_roles(*allowed_roles: str):
    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this action",
            )
        return current_user

    return _checker


def check_auth_rate_limit(request: Request) -> None:
    settings = get_settings()
    ip = get_client_ip(request)
    rate_limiter.check(f"auth:{ip}", settings.RATE_LIMIT_AUTH_PER_MINUTE)


def check_upload_rate_limit(request: Request) -> None:
    settings = get_settings()
    ip = get_client_ip(request)
    rate_limiter.check(f"upload:{ip}", settings.RATE_LIMIT_UPLOAD_PER_MINUTE)


def ensure_candidate_access(candidate: CandidateProfile, user: User) -> None:
    """Enforce strict tenant/role isolation for candidate profiles and resumes."""
    if user.role == "admin":
        return
    if user.role == "job_seeker":
        if candidate.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You may only access your own candidate profile",
            )
        return
    if user.role == "recruiter":
        # A recruiter can access candidates they uploaded/own, or registered job seekers who opted in
        if candidate.owner_recruiter_id == user.id:
            return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access another recruiter's private candidate data",
        )
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
