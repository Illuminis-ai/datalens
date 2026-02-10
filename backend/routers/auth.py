import os
import shutil
import logging

from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.orm import Session

from database import get_db
from models.user import User
from models.auth_schemas import (
    UserRegister,
    UserLogin,
    TokenResponse,
    UserOut,
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from services.auth_service import (
    hash_password,
    verify_password,
    create_access_token,
    generate_reset_token,
    get_current_user,
)
from utils.local_storage import UPLOAD_DIR

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(body: UserRegister, db: Session = Depends(get_db)):
    # Validate
    if not body.first_name.strip():
        raise HTTPException(status_code=400, detail="First name is required")
    if not body.last_name.strip():
        raise HTTPException(status_code=400, detail="Last name is required")
    if not body.email.strip():
        raise HTTPException(status_code=400, detail="Email is required")
    if not body.company.strip():
        raise HTTPException(status_code=400, detail="Company name is required")
    if len(body.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    VALID_JOB_FUNCTIONS = [
        "Analyst", "Operations Manager", "Executive", "Customer Support",
        "Sales", "Marketing", "Finance", "Procurement", "Other",
    ]
    if body.job_function and body.job_function not in VALID_JOB_FUNCTIONS:
        raise HTTPException(status_code=400, detail=f"Invalid job function. Must be one of: {', '.join(VALID_JOB_FUNCTIONS)}")

    # Check duplicate email
    existing = db.query(User).filter(User.email == body.email.lower().strip()).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        email=body.email.lower().strip(),
        first_name=body.first_name.strip(),
        last_name=body.last_name.strip(),
        company=body.company.strip(),
        job_title=body.job_title.strip() if body.job_title else None,
        job_function=body.job_function,
        hashed_password=hash_password(body.password),
        role="guest",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": user.id})
    logger.info("User registered: %s (%s)", user.email, user.role)

    return TokenResponse(
        access_token=token,
        user=UserOut.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(body: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.lower().strip()).first()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")

    token = create_access_token({"sub": user.id})
    logger.info("User logged in: %s", user.email)

    return TokenResponse(
        access_token=token,
        user=UserOut.model_validate(user),
    )


@router.post("/forgot-password")
def forgot_password(body: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.lower().strip()).first()
    if not user:
        # Don't reveal whether email exists
        return {"detail": "If an account with that email exists, a reset link has been sent."}

    reset_token = generate_reset_token()
    user.reset_token = reset_token
    db.commit()

    # In production, send email. For now, log to console.
    logger.info("PASSWORD RESET TOKEN for %s: %s", user.email, reset_token)
    logger.info("Reset URL: http://localhost:5173/reset-password?token=%s", reset_token)

    return {"detail": "If an account with that email exists, a reset link has been sent."}


@router.post("/reset-password")
def reset_password(body: ResetPasswordRequest, db: Session = Depends(get_db)):
    if len(body.new_password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    user = db.query(User).filter(User.reset_token == body.token).first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    user.hashed_password = hash_password(body.new_password)
    user.reset_token = None
    db.commit()

    logger.info("Password reset for: %s", user.email)
    return {"detail": "Password has been reset successfully"}


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user)):
    """Clear local file cache for the current user."""
    user_prefix = os.path.join(UPLOAD_DIR, "data", "projects")

    if os.path.isdir(user_prefix):
        # Find and remove directories that start with the user's ID
        for entry in os.listdir(user_prefix):
            if entry.startswith(current_user.id):
                target = os.path.join(user_prefix, entry)
                shutil.rmtree(target, ignore_errors=True)
                logger.info("Cleared local cache: %s", target)

    return {"detail": "Logged out, local cache cleared"}
