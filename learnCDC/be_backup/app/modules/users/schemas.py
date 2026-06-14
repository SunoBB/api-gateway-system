from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, EmailStr, constr, UUID4
from datetime import datetime


class UserEntity(BaseModel):
    id: UUID
    user_name: str
    email: EmailStr
    phone_number: Optional[str] = None
    role: str
    is_active: bool = True
    is_locked: bool = False
    locked_at: Optional[datetime] = None
    lock_reason: Optional[str] = None
    unlock_reason: Optional[str] = None
    unlocked_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mod = True


# Request Schemas
class UserRegisterRequest(BaseModel):
    user_name: str
    email: EmailStr
    password: str
    password_confirm: str
    phone_number: Optional[str] = None
    role: str = "user"


class UpdateUserRequest(BaseModel):
    user_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone_number: Optional[str] = None
    role: Optional[str] = None
    is_locked: Optional[bool] = None
    secret_key: Optional[str] = None


class LockUserRequest(BaseModel):
    reason: str


class UnlockUserRequest(BaseModel):
    reason: Optional[str] = None


# Response Schemas
class UserResponse(BaseModel):
    id: Optional[UUID] = None
    user_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone_number: Optional[str] = None
    role_name: Optional[str] = None
    is_locked: Optional[bool] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    online: Optional[bool] = None
    secret_key: Optional[str] = None

    class Config:
        orm_mod = True


class UserDetailResponse(UserResponse):
    locked_at: Optional[datetime] = None
    lock_reason: Optional[str] = None
    unlocked_at: Optional[datetime] = None
    unlock_reason: Optional[str] = None


# Profile Update Schemas
class UpdateProfileRequest(BaseModel):
    """Schema for flexible profile updates - all fields are optional"""
    user_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone_number: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "user_name": "new_username",
                "email": "newemail@example.com",
                "phone_number": "+1234567890"
            }
        }


class UpdateProfileResponse(BaseModel):
    user_name: str
    email: EmailStr
    phone_number: Optional[str] = None


class UserDeleteRequest(BaseModel):
    user_ids: list[UUID]