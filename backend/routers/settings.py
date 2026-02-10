import logging

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from models.user import User
from models.settings import AppSettings
from models.auth_schemas import SettingsOut, SettingsUpdate
from services.auth_service import require_role

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("")
def get_settings(
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    settings = db.query(AppSettings).first()
    return {
        "downloads_enabled": settings.downloads_enabled,
        "role_permissions": settings.role_permissions,
    }


@router.put("")
def update_settings(
    body: SettingsUpdate,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    settings = db.query(AppSettings).first()
    if body.downloads_enabled is not None:
        settings.downloads_enabled = body.downloads_enabled
    if body.role_permissions is not None:
        settings.role_permissions = body.role_permissions
    db.commit()
    db.refresh(settings)
    logger.info("Settings updated by admin: %s", current_user.email)
    return {
        "downloads_enabled": settings.downloads_enabled,
        "role_permissions": settings.role_permissions,
    }
