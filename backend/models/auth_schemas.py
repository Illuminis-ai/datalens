from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


class UserRegister(BaseModel):
    first_name: str
    last_name: str
    email: str
    company: str
    job_title: Optional[str] = None
    job_function: Optional[str] = None
    password: str


class UserLogin(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: str
    email: str
    first_name: str
    last_name: str
    company: str | None = None
    job_title: str | None = None
    job_function: str | None = None
    role: str
    is_active: bool
    avatar_color: str | None = None
    avatar_url: str | None = None
    created_at: datetime | None = None

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    company: Optional[str] = None
    job_title: Optional[str] = None
    job_function: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None


class ProfileUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    company: Optional[str] = None
    job_title: Optional[str] = None
    job_function: Optional[str] = None
    avatar_color: Optional[str] = None


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


class AdminCreateUser(BaseModel):
    first_name: str
    last_name: str
    email: str
    company: str
    job_title: Optional[str] = None
    job_function: Optional[str] = None
    password: str
    role: str = "guest"


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


class SettingsOut(BaseModel):
    downloads_enabled: bool
    role_permissions: Optional[dict] = None

    class Config:
        from_attributes = True


class SettingsUpdate(BaseModel):
    downloads_enabled: Optional[bool] = None
    role_permissions: Optional[dict] = None
