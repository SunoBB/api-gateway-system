import logging

logger = logging.getLogger(__name__)

def example_task():
    logger.info("Running example cron task")
    # Your task logic here

def cleanup_task():
    logger.info("Running cleanup task")
    # Cleanup logic
