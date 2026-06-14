from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, EmailStr
from typing import Optional


class UserBase(BaseModel):
    id: UUID
    user_name: str
    email: str
    password: str
    phone_number: str
    is_locked: bool = False
    locked_at: Optional[datetime] = None
    lock_reason: Optional[str] = None
    unlocked_at: Optional[datetime] = None
    unlock_reason: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    role_name: Optional[str] = None
    ip: Optional[str] = None
    secret_key: Optional[str] = None
    salt: Optional[str] = None

    class Config:
        from_attributes = True


class User(UserBase):
    created_at: datetime

    class Config:
        from_attributes = True


class UserRegisterRequest(BaseModel):
    user_name: str
    email: EmailStr
    password: str
    password_confirm: str
    phone_number: str


class UserRegisterResponse(BaseModel):
    id: str
    user_name: str
    email: EmailStr
    role: str
    phone_number: str
    access_token: str
    refresh_token: str

    class Config:
        from_attributes = True


class UserLoginRequest(BaseModel):
    user_name: str
    password: str


class UserLoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    role: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str
    password_confirm: str


class ChangePasswordResponse(BaseModel):
    access_token: str
    refresh_token: str
    type_token: str
    role: str

    class Config:
        from_attributes = True


class ResetPasswordRequest(BaseModel):
    email: str
    otp: str
    new_password: str
    password_confirm: str


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class RefreshTokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    role: str

    class Config:
        from_attributes = True


class GetAllUserResponse(BaseModel):
    id: str
    user_name: str
    email: str
    phone_number: str
    is_locked: bool = False
    lock_reason: Optional[str] = None

    class Config:
        from_attributes = True


class GetUserByIdResponse(BaseModel):
    id: str
    user_name: str
    email: str
    phone_number: str
    is_locked: bool = False
    locked_at: Optional[str] = None
    lock_reason: Optional[str] = None
    unlocked_at: Optional[str] = None
    unlock_reason: Optional[str] = None

    class Config:
        from_attributes = True


class ProfileResponse(BaseModel):
    user_id: Optional[str]
    email: Optional[str]
    user_name: Optional[str]
    role: Optional[str]
    phone_number: Optional[str]
    secret_key: Optional[str]

    class Config:
        from_attributes = True


class ResetSecretKeyResponse(BaseModel):
    secret_key: str

    class Config:
        from_attributes = True
