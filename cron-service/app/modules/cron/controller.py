from fastapi import APIRouter
from .scheduler import scheduler
from .schema import JobCreate, JobResponse
from .tasks import example_task
from typing import List

router = APIRouter(prefix="/cron", tags=["Cron"])

@router.get("/jobs", response_model=List[JobResponse])
def list_jobs():
    jobs = []
    for job in scheduler.get_jobs():
        jobs.append({
            "job_id": job.id,
            "next_run": job.next_run_time,
            "trigger": str(job.trigger)
        })
    return jobs

@router.post("/jobs")
def create_job(data: JobCreate):
    scheduler.add_job(data.job_id, data.cron_expression, example_task)
    return {"message": f"Job {data.job_id} created"}

@router.delete("/jobs/{job_id}")
def delete_job(job_id: str):
    scheduler.remove_job(job_id)
    return {"message": f"Job {job_id} deleted"}
