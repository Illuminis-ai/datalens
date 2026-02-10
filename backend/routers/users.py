import os
import uuid
import logging

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from fastapi.responses import Response
from sqlalchemy.orm import Session

from database import get_db
from models.user import User
from models.auth_schemas import UserOut, UserUpdate, ProfileUpdate, PasswordChange, AdminCreateUser
from services.auth_service import get_current_user, require_role, hash_password, verify_password
from utils.aws_s3 import get_s3_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/users", tags=["users"])

VALID_ROLES = {"guest", "analyst", "power_user", "admin"}

VALID_JOB_FUNCTIONS = [
    "Analyst", "Operations Manager", "Executive", "Customer Support",
    "Sales", "Marketing", "Finance", "Procurement", "Other",
]

ALLOWED_IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
MAX_AVATAR_SIZE = 5 * 1024 * 1024  # 5MB

# S3 key prefix for avatar images
S3_AVATAR_PREFIX = "avatars/"

# Map extensions to MIME types for serving
_MIME_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.put("/me", response_model=UserOut)
def update_me(
    body: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == current_user.id).first()

    if body.first_name is not None:
        if not body.first_name.strip():
            raise HTTPException(status_code=400, detail="First name is required")
        user.first_name = body.first_name.strip()
    if body.last_name is not None:
        if not body.last_name.strip():
            raise HTTPException(status_code=400, detail="Last name is required")
        user.last_name = body.last_name.strip()
    if body.email is not None:
        email = body.email.lower().strip()
        if not email:
            raise HTTPException(status_code=400, detail="Email is required")
        existing = db.query(User).filter(User.email == email, User.id != user.id).first()
        if existing:
            raise HTTPException(status_code=409, detail="Email already in use")
        user.email = email
    if body.company is not None:
        if not body.company.strip():
            raise HTTPException(status_code=400, detail="Company name is required")
        user.company = body.company.strip()
    if body.job_title is not None:
        user.job_title = body.job_title.strip() or None
    if body.job_function is not None:
        if body.job_function and body.job_function not in VALID_JOB_FUNCTIONS:
            raise HTTPException(status_code=400, detail=f"Invalid job function")
        user.job_function = body.job_function or None
    if body.avatar_color is not None:
        user.avatar_color = body.avatar_color

    db.commit()
    db.refresh(user)
    logger.info("User profile updated: %s", user.email)
    return UserOut.model_validate(user)


@router.post("/me/avatar", response_model=UserOut)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported image type. Use JPG, PNG, GIF, or WebP.")

    contents = await file.read()
    if len(contents) > MAX_AVATAR_SIZE:
        raise HTTPException(status_code=400, detail="Image exceeds 5MB limit.")

    user = db.query(User).filter(User.id == current_user.id).first()
    s3 = get_s3_client()

    # Remove old avatar from S3 if it exists
    if user.avatar_url:
        old_filename = user.avatar_url.split("/")[-1]
        old_s3_key = f"{S3_AVATAR_PREFIX}{old_filename}"
        try:
            s3.delete_file(old_s3_key)
        except Exception:
            logger.warning("Could not delete old avatar from S3: %s", old_s3_key)

    # Upload new avatar to S3
    filename = f"{user.id}{ext}"
    s3_key = f"{S3_AVATAR_PREFIX}{filename}"
    content_type = _MIME_TYPES.get(ext, "application/octet-stream")
    s3.upload_file(contents, s3_key, content_type=content_type)

    user.avatar_url = f"/api/users/avatars/{filename}"
    db.commit()
    db.refresh(user)
    logger.info("Avatar uploaded for: %s", user.email)
    return UserOut.model_validate(user)


@router.delete("/me/avatar", response_model=UserOut)
def delete_avatar(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == current_user.id).first()
    if user.avatar_url:
        filename = user.avatar_url.split("/")[-1]
        s3_key = f"{S3_AVATAR_PREFIX}{filename}"
        try:
            s3 = get_s3_client()
            s3.delete_file(s3_key)
        except Exception:
            logger.warning("Could not delete avatar from S3: %s", s3_key)
        user.avatar_url = None
        db.commit()
        db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/avatars/{filename}")
def serve_avatar(filename: str):
    """Serve avatar images from S3."""
    s3_key = f"{S3_AVATAR_PREFIX}{filename}"
    s3 = get_s3_client()

    try:
        data = s3.download_file(s3_key)
    except Exception:
        raise HTTPException(status_code=404, detail="Avatar not found")

    ext = os.path.splitext(filename)[1].lower()
    content_type = _MIME_TYPES.get(ext, "application/octet-stream")
    return Response(content=data, media_type=content_type)


@router.post("/me/password")
def change_password(
    body: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(body.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    if len(body.new_password) < 6:
        raise HTTPException(status_code=400, detail="New password must be at least 6 characters")

    user = db.query(User).filter(User.id == current_user.id).first()
    user.hashed_password = hash_password(body.new_password)
    db.commit()
    logger.info("Password changed for: %s", user.email)
    return {"detail": "Password updated successfully"}


@router.post("", response_model=UserOut, status_code=201)
def admin_create_user(
    body: AdminCreateUser,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    if not body.first_name.strip():
        raise HTTPException(status_code=400, detail="First name is required")
    if not body.last_name.strip():
        raise HTTPException(status_code=400, detail="Last name is required")
    if not body.email.strip():
        raise HTTPException(status_code=400, detail="Email is required")
    if not body.company.strip():
        raise HTTPException(status_code=400, detail="Company is required")
    if len(body.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    if body.role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of: {', '.join(VALID_ROLES)}")
    if body.job_function and body.job_function not in VALID_JOB_FUNCTIONS:
        raise HTTPException(status_code=400, detail="Invalid job function")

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
        role=body.role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info("User created by admin: %s (%s)", user.email, user.role)
    return UserOut.model_validate(user)


@router.get("", response_model=list[UserOut])
def list_users(
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [UserOut.model_validate(u) for u in users]


@router.get("/{user_id}", response_model=UserOut)
def get_user(
    user_id: str,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserOut.model_validate(user)


@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: str,
    body: UserUpdate,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if body.first_name is not None:
        if not body.first_name.strip():
            raise HTTPException(status_code=400, detail="First name is required")
        user.first_name = body.first_name.strip()
    if body.last_name is not None:
        if not body.last_name.strip():
            raise HTTPException(status_code=400, detail="Last name is required")
        user.last_name = body.last_name.strip()
    if body.email is not None:
        email = body.email.lower().strip()
        if not email:
            raise HTTPException(status_code=400, detail="Email is required")
        existing = db.query(User).filter(User.email == email, User.id != user.id).first()
        if existing:
            raise HTTPException(status_code=409, detail="Email already in use")
        user.email = email
    if body.company is not None:
        if not body.company.strip():
            raise HTTPException(status_code=400, detail="Company is required")
        user.company = body.company.strip()
    if body.job_title is not None:
        user.job_title = body.job_title.strip() or None
    if body.job_function is not None:
        if body.job_function and body.job_function not in VALID_JOB_FUNCTIONS:
            raise HTTPException(status_code=400, detail="Invalid job function")
        user.job_function = body.job_function or None
    if body.role is not None:
        if body.role not in VALID_ROLES:
            raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of: {', '.join(VALID_ROLES)}")
        # Prevent removing last admin
        if user.role == "admin" and body.role != "admin":
            admin_count = db.query(User).filter(User.role == "admin", User.id != user_id).count()
            if admin_count == 0:
                raise HTTPException(status_code=400, detail="Cannot remove the last admin")
        user.role = body.role
    if body.is_active is not None:
        # Prevent deactivating last admin
        if user.role == "admin" and not body.is_active:
            active_admin_count = db.query(User).filter(
                User.role == "admin", User.is_active == True, User.id != user_id
            ).count()
            if active_admin_count == 0:
                raise HTTPException(status_code=400, detail="Cannot deactivate the last admin")
        user.is_active = body.is_active

    db.commit()
    db.refresh(user)
    logger.info("User updated by admin: %s", user.email)
    return UserOut.model_validate(user)


@router.delete("/{user_id}")
def delete_user(
    user_id: str,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Prevent deleting yourself
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")

    # Prevent deleting last admin
    if user.role == "admin":
        admin_count = db.query(User).filter(User.role == "admin", User.id != user_id).count()
        if admin_count == 0:
            raise HTTPException(status_code=400, detail="Cannot delete the last admin")

    db.delete(user)
    db.commit()
    logger.info("User deleted by admin: %s", user.email)
    return {"detail": "User deleted"}
