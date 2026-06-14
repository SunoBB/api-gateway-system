from typing import List, Optional
from uuid import UUID
from datetime import datetime
from croniter import croniter
from app.modules.cron.repository import CronRepository
from app.modules.cron.schema import CronJobCreate, CronJobResponse
from app.modules.cron.tasks import TASK_REGISTRY
from app.modules.cron.scheduler import scheduler
from loguru import logger


class CronService:
    def __init__(self, repository: CronRepository):
        self.repository = repository

    def _convert_datetime_to_iso(self, dt: Optional[datetime]) -> Optional[str]:
        """Convert datetime to ISO format string"""
        return dt.isoformat() if dt else None

    def _convert_response_to_dict(self, response: CronJobResponse) -> dict:
        """Convert response to dictionary with proper serialization"""
        response_dict = response.model_dump()
        response_dict["id"] = str(response_dict["id"])
        response_dict["created_at"] = self._convert_datetime_to_iso(
            response_dict["created_at"]
        )
        response_dict["updated_at"] = self._convert_datetime_to_iso(
            response_dict["updated_at"]
        )
        response_dict["last_run"] = self._convert_datetime_to_iso(
            response_dict["last_run"]
        )
        response_dict["next_run"] = self._convert_datetime_to_iso(
            response_dict["next_run"]
        )
        return response_dict

    async def create_job(self, job: CronJobCreate) -> dict:
        """Create a new cron job"""
        # Validate cron expression
        if not croniter.is_valid(job.schedule):
            raise ValueError(f"Invalid cron expression: {job.schedule}")

        # Validate task type
        if job.task_type not in TASK_REGISTRY:
            raise ValueError(f"Unknown task type: {job.task_type}")

        # Calculate next run time
        next_run = croniter(job.schedule, datetime.now()).get_next(datetime)

        # Create job in database
        created_job = await self.repository.create_job(
            name=job.name,
            schedule=job.schedule,
            task_type=job.task_type,
            task_params=job.task_params,
            is_active=job.is_active,
            description=job.description,
            next_run=next_run,
        )

        # Add job to scheduler if active
        if job.is_active:
            await scheduler.add_job(created_job)

        # Convert to response model and then to dict with proper serialization
        response = CronJobResponse(**created_job.model_dump())
        return self._convert_response_to_dict(response)

    async def list_jobs(self) -> List[dict]:
        """List all cron jobs"""
        jobs = await self.repository.list_jobs()
        return [
            self._convert_response_to_dict(CronJobResponse(**job.model_dump()))
            for job in jobs
        ]

    async def delete_job(self, job_id: UUID) -> None:
        """Delete a cron job"""
        # Remove from scheduler first
        await scheduler.remove_job(str(job_id))
        # Then delete from database
        await self.repository.delete_job(job_id)

    async def run_job(self, job_id: UUID) -> None:
        """Manually trigger a cron job"""
        job = await self.repository.get_job(job_id)
        if not job:
            raise ValueError(f"Job not found: {job_id}")

        # Get task handler
        task_handler = TASK_REGISTRY.get(job.task_type)
        if not task_handler:
            raise ValueError(f"Unknown task type: {job.task_type}")

        try:
            # Execute task
            await task_handler(**job.task_params)

            # Update last run time
            await self.repository.update_last_run(job_id, datetime.now())
        except Exception as e:
            logger.error(f"Error executing cron job {job_id}: {e}")
            raise
