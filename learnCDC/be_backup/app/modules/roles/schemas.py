from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from uuid import UUID


class RoleBase(BaseModel):
    name: str


class RoleCreate(RoleBase):
    pass


class RoleUpdate(BaseModel):
    name: Optional[str] = None


class RoleResponse(RoleBase):
    id: UUID
    created_at: datetime
    
    class Config:
        orm_mod = True


class UserRoleCreate(BaseModel):
    user_id: UUID
    role_id: UUID


class UserRoleResponse(BaseModel):
    user_id: UUID
    role_id: UUID
    created_at: datetime
    role: RoleResponse
    
    class Config:
        orm_mod = True