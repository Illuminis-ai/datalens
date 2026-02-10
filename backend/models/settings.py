import json

from sqlalchemy import Column, Integer, Boolean, Text
from database import Base

DEFAULT_ROLE_PERMISSIONS = {
    "guest": {
        "view_projects": True,
        "create_projects": False,
        "download": False,
        "share": False,
        "manage_users": False,
    },
    "analyst": {
        "view_projects": True,
        "create_projects": True,
        "download": True,
        "share": False,
        "manage_users": False,
    },
    "power_user": {
        "view_projects": True,
        "create_projects": True,
        "download": True,
        "share": True,
        "manage_users": False,
    },
    "admin": {
        "view_projects": True,
        "create_projects": True,
        "download": True,
        "share": True,
        "manage_users": True,
    },
}


class AppSettings(Base):
    __tablename__ = "app_settings"

    id = Column(Integer, primary_key=True, default=1)
    downloads_enabled = Column(Boolean, default=True)
    _role_permissions = Column("role_permissions", Text, nullable=True)

    @property
    def role_permissions(self):
        if self._role_permissions:
            return json.loads(self._role_permissions)
        return DEFAULT_ROLE_PERMISSIONS

    @role_permissions.setter
    def role_permissions(self, value):
        self._role_permissions = json.dumps(value) if value else None
