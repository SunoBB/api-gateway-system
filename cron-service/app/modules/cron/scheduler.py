from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import logging

logger = logging.getLogger(__name__)

class CronScheduler:
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.scheduler.start()
    
    def add_job(self, job_id: str, cron_expression: str, func):
        self.scheduler.add_job(
            func,
            CronTrigger.from_crontab(cron_expression),
            id=job_id,
            replace_existing=True
        )
        logger.info(f"Job added: {job_id} with cron: {cron_expression}")
    
    def remove_job(self, job_id: str):
        self.scheduler.remove_job(job_id)
        logger.info(f"Job removed: {job_id}")
    
    def get_jobs(self):
        return self.scheduler.get_jobs()
    
    def shutdown(self):
        self.scheduler.shutdown()

scheduler = CronScheduler()
