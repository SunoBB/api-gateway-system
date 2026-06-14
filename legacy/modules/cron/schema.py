from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from uuid import UUID
from datetime import datetime


class CronJob(BaseModel):
    id: UUID
    name: str
    schedule: str
    task_type: str
    task_params: Dict[str, Any]
    is_active: bool
    description: Optional[str]
    last_run: Optional[datetime]
    next_run: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }


class CronJobBase(BaseModel):
    name: str = Field(..., description="Name of the cron job")
    schedule: str = Field(
        ..., description="Cron schedule expression (e.g. '*/5 * * * *')"
    )
    task_type: str = Field(..., description="Type of task to execute")
    task_params: Optional[Dict[str, Any]] = Field(
        default={}, description="Parameters for the task"
    )
    is_active: bool = Field(default=True, description="Whether the job is active")
    description: Optional[str] = Field(
        default=None, description="Description of the job"
    )


class CronJobCreate(CronJobBase):
    pass


class CronJobResponse(CronJobBase):
    id: UUID
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
