from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from loguru import logger
from app.core.database import get_postgres
from app.modules.cron.repository import CronRepository
from app.modules.cron.tasks import TASK_REGISTRY


class CronScheduler:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.repository = None

    async def init(self):
        """Initialize the scheduler with database connection"""
        try:
            pool = await get_postgres()
            self.repository = CronRepository(pool)
            self.scheduler.start()
            logger.info("✅ Database connection established")
            logger.info("✅ Scheduler started successfully")
            
            await self.load_jobs()
        except Exception as e:
            logger.error(f"❌ Failed to initialize scheduler: {e}")
            raise

    async def load_jobs(self):
        """Load all active jobs from database"""
        try:
            jobs = await self.repository.list_jobs()
            active_jobs = [job for job in jobs if job.is_active]
            
            logger.info(f"📋 Found {len(jobs)} total jobs, {len(active_jobs)} active")
            
            for job in active_jobs:
                self.add_job(job)
                logger.info(f"✅ Loaded job: {job.name}")
                
        except Exception as e:
            logger.error(f"❌ Error loading jobs: {e}")

    def add_job(self, job):
        """Add a job to the scheduler"""
        try:
            if job.task_type not in TASK_REGISTRY:
                logger.error(f"❌ Unknown task type: {job.task_type}")
                return

            # For check_transaction_number task, use interval trigger
            if job.task_type == "check_transaction_number":
                interval_seconds = job.task_params.get("interval_seconds", 30)
                self.scheduler.add_job(
                    TASK_REGISTRY[job.task_type],
                    IntervalTrigger(seconds=interval_seconds),
                    id=str(job.id),
                    kwargs=job.task_params,
                    replace_existing=True,
                )
                logger.info(f"⏰ Added interval job: {job.name} (every {interval_seconds}s)")
                
            elif job.task_type == "change_status_pending_transaction":
                self.scheduler.add_job(
                    TASK_REGISTRY[job.task_type],
                    CronTrigger(hour=0, minute=0),  # Run at midnight (00:00)
                    id=str(job.id),
                    kwargs=job.task_params,
                    replace_existing=True,
                )
                logger.info(f"🌙 Added midnight job: {job.name}")
                
            else:
                # For other tasks, use cron trigger
                self.scheduler.add_job(
                    TASK_REGISTRY[job.task_type],
                    CronTrigger.from_crontab(job.schedule),
                    id=str(job.id),
                    kwargs=job.task_params,
                    replace_existing=True,
                )
                logger.info(f"📅 Added cron job: {job.name} ({job.schedule})")
                
        except Exception as e:
            logger.error(f"❌ Error adding job {job.name}: {e}")

    def remove_job(self, job_id: str):
        """Remove a job from the scheduler"""
        try:
            self.scheduler.remove_job(job_id)
            logger.info(f"🗑️ Removed job: {job_id}")
        except Exception as e:
            logger.error(f"❌ Error removing job {job_id}: {e}")

    def update_job(self, job):
        """Update a job in the scheduler"""
        try:
            self.remove_job(str(job.id))
            if job.is_active:
                self.add_job(job)
            logger.info(f"🔄 Updated job: {job.name}")
        except Exception as e:
            logger.error(f"❌ Error updating job {job.name}: {e}")

    def shutdown(self):
        """Shutdown the scheduler"""
        try:
            self.scheduler.shutdown()
            logger.info("🛑 Scheduler shutdown successfully")
        except Exception as e:
            logger.error(f"❌ Error during scheduler shutdown: {e}")


# Global scheduler instance
scheduler = CronScheduler()