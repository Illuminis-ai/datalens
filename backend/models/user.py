import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Boolean, DateTime
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, nullable=False, index=True)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False, default="")
    company = Column(String, nullable=False)
    job_title = Column(String, nullable=True)
    job_function = Column(String, nullable=True)
    hashed_password = Column(String, nullable=False)
    role = Column(String, nullable=False, default="guest")  # guest, analyst, power_user, admin
    is_active = Column(Boolean, default=True)
    avatar_color = Column(String, nullable=True)
    avatar_url = Column(String, nullable=True)
    reset_token = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
