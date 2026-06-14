from typing import Union
from app.core.dto import SuccessResponse, ErrorResponse
from app.core.utils import error_response, success_response
from app.modules.cron.repository import CronRepository
from app.modules.cron.schema import (
    CronJobCreateRequest,
    CronJobCreateResponse,
    CronJobUpdateRequest,
    CronJobUpdateResponse,
    GetCronJobResponse,
    GetListCronJobResponse,
)

INTERNAL_SERVER_ERROR = "Internal server error"


class CronService:
    def __init__(self, repository: CronRepository):
        self.repository = repository

    async def create_cron_job(
        self, request_data: CronJobCreateRequest
    ) -> Union[SuccessResponse, ErrorResponse]:
        try:
            cron_job = await self.repository.create_cron_job(request_data)
            response = CronJobCreateResponse(
                id=cron_job.id,
                name=cron_job.name,
                description=cron_job.description,
                cron_expression=cron_job.cron_expression,
                is_active=cron_job.is_active,
                created_at=cron_job.created_at,
                updated_at=cron_job.updated_at,
            )
            return success_response(
                message="Cron job created successfully",
                code="CRON_001",
                data=response.model_dump(mode="json"),
            )
        except Exception as e:
            return error_response(
                message="Failed to create cron job",
                code="CRON_002",
                errors=[{"field": "system", "message": str(e)}],
                details={"context": "create_cron_job"},
            )

    async def get_cron_jobs(
        self,
        skip: int = 0,
        limit: int = 10,
    ) -> Union[SuccessResponse, ErrorResponse]:
        try:
            cron_jobs, total = await self.repository.get_all(skip, limit)
            response = GetListCronJobResponse(
                data=[
                    GetCronJobResponse(
                        id=cron_job.id,
                        name=cron_job.name,
                        description=cron_job.description,
                        cron_expression=cron_job.cron_expression,
                        is_active=cron_job.is_active,
                        created_at=cron_job.created_at,
                        updated_at=cron_job.updated_at,
                    )
                    for cron_job in cron_jobs
                ],
                total=total,
                page=(skip // limit) + 1,
                size=limit,
                pages=(total + limit - 1) // limit,
            )
            return SuccessResponse(
                success=True,
                message="Cron jobs fetched successfully",
                code="CRON_003",
                data=response.model_dump(mode="json"),
            )
        except Exception as e:
            return error_response(
                message="Failed to fetch cron jobs",
                code="CRON_004",
                errors=[{"field": "system", "message": str(e)}],
                details={"context": "get_cron_jobs"},
            )

    async def update_cron_job(
        self, id: int, request_data: CronJobUpdateRequest
    ) -> Union[SuccessResponse, ErrorResponse]:
        try:
            cron_job = await self.repository.update_cron_job(id, request_data)
            response = CronJobUpdateResponse(
                id=cron_job.id,
                name=cron_job.name,
                description=cron_job.description,
                cron_expression=cron_job.cron_expression,
                is_active=cron_job.is_active,
                created_at=cron_job.created_at,
                updated_at=cron_job.updated_at,
            )
            return success_response(
                message="Cron job updated successfully",
                code="CRON_005",
                data=response.model_dump(mode="json"),
            )
        except Exception as e:
            return error_response(
                message="Failed to update cron job",
                code="CRON_006",
                errors=[{"field": "system", "message": str(e)}],
                details={"context": "update_cron_job"},
            )

    async def delete_cron_job(self, id: int) -> Union[SuccessResponse, ErrorResponse]:
        try:
            await self.repository.delete_cron_job(id)
            return success_response(
                message="Cron job deleted successfully",
                code="CRON_007",
                data=None,
            )
        except Exception as e:
            return error_response(
                message="Failed to delete cron job",
                code="CRON_008",
                errors=[{"field": "system", "message": str(e)}],
                details={"context": "delete_cron_job"},
            )

    async def get_cron_job_by_id(
        self, id: int
    ) -> Union[SuccessResponse, ErrorResponse]:
        try:
            cron_job = await self.repository.get_by_id(id)
            if not cron_job:
                return error_response(
                    message="Cron job not found",
                    code="CRON_009",
                    errors=[
                        {"field": "id", "message": f"Cron job with ID {id} not found"}
                    ],
                    details={"context": "get_cron_job_by_id"},
                )
            response = GetCronJobResponse(
                id=cron_job.id,
                name=cron_job.name,
                description=cron_job.description,
                cron_expression=cron_job.cron_expression,
                is_active=cron_job.is_active,
                created_at=cron_job.created_at,
                updated_at=cron_job.updated_at,
            )
            return success_response(
                message="Cron job fetched successfully",
                code="CRON_010",
                data=response.model_dump(mode="json"),
            )
        except Exception as e:
            return error_response(
                message="Failed to fetch cron job",
                code="CRON_011",
                errors=[{"field": "system", "message": str(e)}],
                details={"context": "get_cron_job_by_id"},
            )
