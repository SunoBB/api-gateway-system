from pydantic import BaseModel, computed_field, field_validator, validator, HttpUrl
from datetime import datetime, date, timezone
from app.core.timezone import today_tz
from pydantic.config import ConfigDict
from typing import Optional, List
from uuid import UUID

def today_date_utc() -> date:
    # Wrapper giữ tên cũ; dùng APP_TZ (mặc định Asia/Ho_Chi_Minh)
    return today_tz()

class ScholarshipBase(BaseModel):
    title: str
    description: Optional[str] = None
    location: Optional[str] = None
    country: Optional[str] = None
    degree: Optional[str] = None
    major: Optional[str] = None
    requirements: Optional[str] = None
    benefits: Optional[str] = None
    application_url: Optional[str] = None
    deadline: Optional[datetime] = None
    is_active: bool = True
    # deleted_at: Optional[datetime] = None
        
    # Note: Do not validate past deadlines here to avoid blocking reads.
    # Creation/update models below enforce future deadlines explicitly.

class ScholarshipCreate(ScholarshipBase):
    @field_validator("deadline")
    @classmethod
    def no_past_deadline(cls, v: Optional[datetime]):
        if v is None:
            return v
        # So sánh theo ngày (cho phép cùng ngày, khác giờ)
        if v.date() < today_date_utc():
            raise ValueError("Deadline cannot be in the past")
        return v
    
class ScholarshipUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    country: Optional[str] = None
    degree: Optional[str] = None
    major: Optional[str] = None
    requirements: Optional[str] = None
    benefits: Optional[str] = None
    application_url: Optional[str] = None
    deadline: Optional[datetime] = None
    is_active: Optional[bool] = None

    @field_validator("deadline")
    @classmethod
    def no_past_deadline_on_update(cls, v: Optional[datetime]):
        if v is None:
            return v
        if v.date() < today_date_utc():
            raise ValueError("Deadline cannot be in the past")
        return v


class ScholarshipResponse(ScholarshipBase):
    id: UUID
    created_at: datetime
    updated_at: datetime
    deadline: datetime
    class Config:
        orm_mod = True


class ScholarshipWithStats(ScholarshipResponse):
    application_count: int = 0
    favorite_count: int = 0

    # Tính status bằng cách ép deadline -> date để tránh lỗi type
    @computed_field
    @property
    def status(self) -> str:
        deadline_date = self.deadline.date()  # self.deadline là datetime
        return "expired" if deadline_date < today_date_utc() else "open"

    model_config = ConfigDict(orm_mod=True)

class ScholarshipFilter(BaseModel):
    title: Optional[str] = None
    country: Optional[str] = None
    degree: Optional[str] = None
    major: Optional[str] = None
    is_active: Optional[bool] = True
    deadline_before: Optional[datetime] = None
    deadline_after: Optional[datetime] = None
    
class ScholarshipSuggestion(BaseModel):
    scholarship_id: UUID
    name: str
    score: float
