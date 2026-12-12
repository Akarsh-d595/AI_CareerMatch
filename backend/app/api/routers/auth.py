from pathlib import Path
import secrets
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.api.deps import bearer_scheme, check_auth_rate_limit, get_current_user
from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    create_reset_token,
    decode_token,
    hash_password,
    rate_limiter,
    verify_password,
)
from app.db.models import (
    CandidateProfile,
    NotificationPreference,
    RecruiterProfile,
    Resume,
    User,
)
from app.db.session import get_db
from app.schemas.auth import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    ResetPasswordRequest,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserRegisterRequest,
    _: None = Depends(check_auth_rate_limit),
    db: Session = Depends(get_db),
):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists.",
        )

    user = User(
        email=payload.email.lower(),
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.flush()

    if payload.role == "recruiter":
        db.add(
            RecruiterProfile(
                user_id=user.id,
                company_name=(payload.company_name or "Independent Recruiter").strip(),
            )
        )
    else:
        db.add(
            CandidateProfile(
                user_id=user.id,
                full_name=payload.full_name.strip(),
                email=payload.email.lower(),
            )
        )

    db.add(
        NotificationPreference(
            user_id=user.id,
            alerts_enabled=True,
            email_enabled=False,
            frequency="daily",
            min_match_score=60.0,
            reminders_enabled=True,
            unsubscribe_token=secrets.token_urlsafe(24),
        )
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=str(user.id), role=user.role)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(
    payload: UserLoginRequest,
    _: None = Depends(check_auth_rate_limit),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )
    token = create_access_token(subject=str(user.id), role=user.role)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/logout")
def logout(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    _: User = Depends(get_current_user),
):
    if credentials and credentials.credentials:
        payload = decode_token(credentials.credentials)
        rate_limiter.revoke_jti(payload.get("jti", ""))
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    _: None = Depends(check_auth_rate_limit),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    preview_token = None
    if user:
        token = create_reset_token(user.email)
        if settings.DEBUG:
            preview_token = token
    return ForgotPasswordResponse(
        message="If an account matches that email, password reset instructions have been issued.",
        reset_token_preview=preview_token,
    )


@router.post("/reset-password")
def reset_password(
    payload: ResetPasswordRequest,
    _: None = Depends(check_auth_rate_limit),
    db: Session = Depends(get_db),
):
    decoded = decode_token(payload.token)
    if decoded.get("type") != "password_reset":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid reset token")

    email = decoded.get("sub")
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user.hashed_password = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated successfully"}


@router.delete("/account")
def delete_my_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete the current user's account, candidate profile, and stored resume files."""
    if current_user.candidate_profile:
        for res in current_user.candidate_profile.resumes:
            Path(res.file_path).unlink(missing_ok=True)
    # Also remove any resumes uploaded by this user
    uploaded = db.query(Resume).filter(Resume.uploaded_by_user_id == current_user.id).all()
    for res in uploaded:
        Path(res.file_path).unlink(missing_ok=True)

    db.delete(current_user)
    db.commit()
    return {"message": "Account and associated resume data deleted"}
