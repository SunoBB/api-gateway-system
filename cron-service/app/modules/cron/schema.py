from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class JobCreate(BaseModel):
    job_id: str
    cron_expression: str
    description: Optional[str] = None

class JobResponse(BaseModel):
    job_id: str
    next_run: Optional[datetime]
    trigger: str
