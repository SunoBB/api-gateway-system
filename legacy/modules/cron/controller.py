from fastapi import APIRouter, Depends, status
from app.core.utils import error_response
from app.modules.cron.service import CronService
from app.modules.cron.schema import CronJobCreate, CronJobResponse
from typing import List, Union
from uuid import UUID
from app.core.database import get_postgres
from app.modules.cron.repository import CronRepository
from app.core.dto import ErrorResponse, SuccessResponse

cron_controller = APIRouter()


async def get_cron_service():
    pool = await get_postgres()
    repository = CronRepository(pool)
    return CronService(repository)


@cron_controller.post(
    "/jobs",
    response_model=Union[SuccessResponse[CronJobResponse], ErrorResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_cron_job(
    job: CronJobCreate, service: CronService = Depends(get_cron_service)
) -> Union[SuccessResponse[CronJobResponse], ErrorResponse]:
    """Create a new cron job"""
    try:
        result = await service.create_job(job)
        return SuccessResponse(
            success=True,
            message="Cron job created successfully",
            code="CRN_001",
            response_code=status.HTTP_201_CREATED,
            data=result,
        )
    except Exception as e:
        return error_response(
            message="Failed to create cron job",
            code="CRN_002",
            response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            errors=[{"field": "system", "message": str(e)}],
            details={"context": "create_cron_job"},
        )


@cron_controller.get(
    "/jobs",
    response_model=Union[SuccessResponse[List[CronJobResponse]], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def list_cron_jobs(
    service: CronService = Depends(get_cron_service),
) -> Union[SuccessResponse[List[CronJobResponse]], ErrorResponse]:
    """List all cron jobs"""
    try:
        jobs = await service.list_jobs()
        return SuccessResponse(
            success=True,
            response_code=status.HTTP_200_OK,
            message="Cron jobs retrieved successfully",
            code="CRN_003",
            data=jobs,
        )
    except Exception as e:
        return error_response(
            message="Failed to list cron jobs",
            code="CRN_004",
            response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            errors=[{"field": "system", "message": str(e)}],
            details={"context": "list_cron_jobs"},
        )


@cron_controller.delete(
    "/jobs/{job_id}",
    response_model=Union[SuccessResponse, ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def delete_cron_job(
    job_id: UUID, service: CronService = Depends(get_cron_service)
) -> Union[SuccessResponse, ErrorResponse]:
    """Delete a cron job"""
    try:
        await service.delete_job(job_id)
        return SuccessResponse(
            success=True,
            response_code=status.HTTP_200_OK,
            message="Cron job deleted successfully",
            code="CRN_005",
        )
    except Exception as e:
        return error_response(
            message="Failed to delete cron job",
            code="CRN_006",
            response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            errors=[{"field": "system", "message": str(e)}],
            details={"context": "delete_cron_job"},
        )


@cron_controller.post(
    "/jobs/{job_id}/run",
    response_model=Union[SuccessResponse, ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def run_cron_job(
    job_id: UUID, service: CronService = Depends(get_cron_service)
) -> Union[SuccessResponse, ErrorResponse]:
    """Manually trigger a cron job"""
    try:
        await service.run_job(job_id)
        return SuccessResponse(
            success=True,
            response_code=status.HTTP_200_OK,
            message="Cron job executed successfully",
            code="CRN_007",
        )
    except Exception as e:
        return error_response(
            response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            message="Failed to execute cron job",
            code="CRN_008",
            errors=[{"field": "system", "message": str(e)}],
            details={"context": "run_cron_job"},
        )
