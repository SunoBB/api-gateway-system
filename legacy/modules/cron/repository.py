from typing import List, Optional
from uuid import UUID
from datetime import datetime
from asyncpg import Pool
from app.modules.cron.schema import CronJob
from loguru import logger
import json


class CronRepository:
    def __init__(self, pool: Pool):
        self.pool = pool

    async def create_job(
        self,
        name: str,
        schedule: str,
        task_type: str,
        task_params: dict,
        is_active: bool,
        description: Optional[str],
        next_run: datetime,
    ) -> CronJob:
        """Create a new cron job"""
        try:
            # Convert task_params to JSON string
            task_params_json = json.dumps(task_params)

            async with self.pool.acquire() as conn:
                # check name job is already exists
                job = await conn.fetchrow(
                    "SELECT * FROM cron_jobs WHERE name = $1", name
                )
                if job:
                    raise ValueError(f"Job with name {name} already exists")
                job = await conn.fetchrow(
                    """
                    INSERT INTO cron_jobs (
                        name, schedule, task_type, task_params,
                        is_active, description, next_run
                    )
                    VALUES ($1, $2, $3, $4, $5, $6, $7)
                    RETURNING *
                    """,
                    name,
                    schedule,
                    task_type,
                    task_params_json,
                    is_active,
                    description,
                    next_run,
                )
                # Parse task_params back to dict
                job_dict = dict(job)
                job_dict["task_params"] = json.loads(job_dict["task_params"])
                return CronJob(**job_dict)
        except Exception as e:
            logger.error(f"Error creating cron job: {e}")
            raise

    async def list_jobs(self) -> List[CronJob]:
        """List all cron jobs"""
        try:
            async with self.pool.acquire() as conn:
                jobs = await conn.fetch(
                    "SELECT * FROM cron_jobs ORDER BY created_at DESC"
                )
                return [
                    CronJob(
                        **{**dict(job), "task_params": json.loads(job["task_params"])}
                    )
                    for job in jobs
                ]
        except Exception as e:
            logger.error(f"Error listing cron jobs: {e}")
            raise

    async def get_job(self, job_id: UUID) -> Optional[CronJob]:
        """Get a cron job by ID"""
        try:
            async with self.pool.acquire() as conn:
                job = await conn.fetchrow(
                    "SELECT * FROM cron_jobs WHERE id = $1", job_id
                )
                if not job:
                    return None
                job_dict = dict(job)
                job_dict["task_params"] = json.loads(job_dict["task_params"])
                return CronJob(**job_dict)
        except Exception as e:
            logger.error(f"Error getting cron job: {e}")
            raise

    async def delete_job(self, job_id: UUID) -> None:
        """Delete a cron job"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute("DELETE FROM cron_jobs WHERE id = $1", job_id)
        except Exception as e:
            logger.error(f"Error deleting cron job: {e}")
            raise

    async def update_last_run(self, job_id: UUID, last_run: datetime) -> None:
        """Update the last run time of a cron job"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(
                    """
                    UPDATE cron_jobs 
                    SET last_run = $1, updated_at = CURRENT_TIMESTAMP
                    WHERE id = $2
                    """,
                    last_run,
                    job_id,
                )
        except Exception as e:
            logger.error(f"Error updating cron job last run: {e}")
            raise
