from fastapi import FastAPI
from app.modules.cron.controller import router
from app.modules.cron.scheduler import scheduler
from app.modules.cron.tasks import example_task, cleanup_task

app = FastAPI(title="Cron Service")
app.include_router(router)

@app.on_event("startup")
def startup():
    # Add default jobs
    scheduler.add_job("daily_cleanup", "0 0 * * *", cleanup_task)
    scheduler.add_job("hourly_check", "0 * * * *", example_task)

@app.on_event("shutdown")
def shutdown():
    scheduler.shutdown()

@app.get("/health")
def health():
    return {"status": "healthy", "jobs": len(scheduler.get_jobs())}
