from typing import Union
from fastapi import APIRouter, Depends, Request, Query, status
from asyncpg import Pool
from uuid import UUID

from app.core.database import get_postgres
from app.core.dto import ErrorResponse, SuccessResponse
from app.deps.auth import AuthGuard
from app.modules.scholarships.repositories import ScholarshipRepository
from app.modules.scholarships.services import ScholarshipService
from app.modules.scholarships.schemas import (
    ScholarshipCreate,
    ScholarshipUpdate,
    ScholarshipResponse,
    ScholarshipWithStats,
    ScholarshipFilter
)

scholarship_controllers = APIRouter()


def get_scholarship_repository(pool: Pool = Depends(get_postgres)):
    return ScholarshipRepository(pool)


def get_scholarship_service(
    request: Request,
    repository: ScholarshipRepository = Depends(get_scholarship_repository),
):
    return ScholarshipService(repository, request)


@scholarship_controllers.post(
    "/scholarships",
    response_model=Union[SuccessResponse[ScholarshipResponse], ErrorResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_scholarship(
    scholarship_data: ScholarshipCreate,
    scholarship_service: ScholarshipService = Depends(get_scholarship_service),
    current_user: dict = Depends(AuthGuard(["admin", "mod"])),
):
    """Create a new scholarship (Admin/Moderator only)"""
    return await scholarship_service.create_scholarship(scholarship_data, current_user["user_id"])

@scholarship_controllers.get(
    "/scholarships/my/list",
    response_model=Union[SuccessResponse[dict], ErrorResponse],
    status_code=status.HTTP_200_OK
)
async def list_my_scholarships(
    filter_status: str = Query(None),
    q: str = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    order_by: str = Query("desc", description="Order by 'asc' or 'desc'"),
    scholarship_service: ScholarshipService = Depends(get_scholarship_service),
    current_user: dict = Depends(AuthGuard(["admin", "mod"]))
):
    """List scholarships created by current MOD/ADMIN"""
    return await scholarship_service.list_my_scholarships(
        user_id=current_user["user_id"],
        filter_status=filter_status,
        q=q,
        page=page,
        size=size,
        order=order_by
    )

@scholarship_controllers.get(
    "/scholarships",
    response_model=Union[SuccessResponse[dict], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def get_scholarships(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    title: str = Query(None, description="Filter by title"),
    country: str = Query(None, description="Filter by country"),
    degree: str = Query(None, description="Filter by degree"),
    major: str = Query(None, description="Filter by major"),
    is_active: bool = Query(True, description="Filter by active status"),
    deadline_before: str = Query(None, description="Filter by deadline before (YYYY-MM-DD)"),
    deadline_after: str = Query(None, description="Filter by deadline after (YYYY-MM-DD)"),
    scholarship_service: ScholarshipService = Depends(get_scholarship_service),
):
    """Get scholarships with filters and pagination (Public)"""
    
    # Build filters
    filters = ScholarshipFilter(
        title=title,
        country=country,
        degree=degree,
        major=major,
        is_active=is_active,
        deadline_before=deadline_before,
        deadline_after=deadline_after
    )
    
    return await scholarship_service.get_scholarships(filters, page, limit)


@scholarship_controllers.get(
    "/scholarships/expiring/soon",
    response_model=Union[SuccessResponse[list], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def get_expiring_scholarships(
    days: int = Query(7, ge=1, le=30, description="Days until expiration"),
    scholarship_service: ScholarshipService = Depends(get_scholarship_service),
    current_user: dict = Depends(AuthGuard(["admin", "mod"])),
):
    """Get scholarships expiring soon (Admin/Moderator only)"""
    return await scholarship_service.get_expiring_scholarships(days)


@scholarship_controllers.get(
    "/scholarships/my/{scholarship_id}",
    response_model=Union[SuccessResponse[dict], ErrorResponse],
    status_code=status.HTTP_200_OK
)
async def get_my_scholarship_detail(
    scholarship_id: UUID,
    scholarship_service: ScholarshipService = Depends(get_scholarship_service),
    current_user: dict = Depends(AuthGuard(["admin", "mod"]))
):
    """Get detail of a scholarship created by current MOD/ADMIN"""
    return await scholarship_service.get_my_scholarship_by_id(
        user_id=current_user["user_id"],
        scholarship_id=scholarship_id
    )

@scholarship_controllers.get(
    "/scholarships/{scholarship_id}",
    response_model=Union[SuccessResponse[ScholarshipWithStats], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def get_scholarship(
    scholarship_id: UUID,
    scholarship_service: ScholarshipService = Depends(get_scholarship_service),
):
    """Get scholarship by ID (Public)"""
    return await scholarship_service.get_scholarship(scholarship_id)


@scholarship_controllers.put(
    "/scholarships/{scholarship_id}",
    response_model=Union[SuccessResponse[ScholarshipResponse], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def update_scholarship(
    scholarship_id: UUID,
    update_data: ScholarshipUpdate,
    scholarship_service: ScholarshipService = Depends(get_scholarship_service),
    current_user: dict = Depends(AuthGuard(["admin", "mod"])),
):
    """Update scholarship (Admin/Moderator only)"""
    return await scholarship_service.update_scholarship(scholarship_id, update_data)


@scholarship_controllers.delete(
    "/scholarships/{scholarship_id}",
    response_model=Union[SuccessResponse[None], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def delete_scholarship(
    scholarship_id: UUID,
    scholarship_service: ScholarshipService = Depends(get_scholarship_service),
    current_user: dict = Depends(AuthGuard(["admin"])),
):
    """Delete scholarship (Admin only)"""
    return await scholarship_service.delete_scholarship(scholarship_id)


@scholarship_controllers.post(
    "/scholarships/viewed",
    response_model=Union[SuccessResponse[None], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def log_viewed_scholarships(
    count: int = Query(..., ge=1, le=100, description="Number of scholarships viewed"),
    scholarship_service: ScholarshipService = Depends(get_scholarship_service),
    current_user: dict = Depends(AuthGuard(["user", "admin", "mod"]))
):
    """Record that the current user viewed N scholarships (for activity tracking)."""
    await scholarship_service.log_viewed_scholarships(current_user["user_id"], count)
    return SuccessResponse(message="Logged", code="SCHOLARSHIP_VIEWED_LOGGED", data=None)
