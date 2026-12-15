from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

UserRole = Literal["organization_admin", "employee"]
AccountType = Literal["admin", "employee"]


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)
    account_type: Optional[AccountType] = None


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str = Field(min_length=1, max_length=120)
    organization_id: Optional[UUID] = None
    department_id: Optional[UUID] = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class UserProfile(BaseModel):
    id: UUID
    email: Optional[str] = None
    organization_id: UUID
    organization_name: Optional[str] = None
    department_id: Optional[UUID] = None
    department_name: Optional[str] = None
    department_code: Optional[str] = None
    full_name: str
    job_title: Optional[str] = None
    avatar_url: Optional[str] = None
    role: UserRole
    created_at: Optional[datetime] = None


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    job_title: Optional[str] = Field(default=None, max_length=120)


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    user: UserProfile


class RegisterResponse(BaseModel):
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    user: UserProfile
    email_confirmation_required: bool = False
    message: str = "Registration successful."
