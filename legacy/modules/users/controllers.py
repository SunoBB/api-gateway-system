from datetime import datetime
from typing import Union
from fastapi import APIRouter, Depends, Path, Body, Query, status
from app.core.database import get_postgres
from app.core.dto import ErrorResponse, PaginatedResponse, SuccessResponse
from asyncpg import Pool
from app.modules.users.repositories import UserRepository
from app.modules.users.schemas import (
    UpdateProfileRequest,
    UpdateProfileResponse,
    UserDeleteRequest,
    UserRegisterRequest,
    UpdateUserRequest,
    UserResponse,
    UserDetailResponse,
)
from app.modules.users.services import UserService
from app.deps.auth import AuthGuard

users_controllers = APIRouter()


def get_user_repository(pool: Pool = Depends(get_postgres)):
    return UserRepository(pool)


def get_user_service(
    repository: UserRepository = Depends(get_user_repository),
):
    return UserService(repository)


@users_controllers.get(
    "/users",
    response_model=Union[PaginatedResponse[UserResponse], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def get_users(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    user_name: str = Query(None, description="Filter by username"),
    email: str = Query(None, description="Filter by email"),
    created_at: datetime = Query(None, description="Filter by creation date"),
    service: UserService = Depends(get_user_service),
    _: dict = Depends(AuthGuard(["admin"])),
) -> Union[PaginatedResponse[UserResponse], ErrorResponse]:
    """Get paginated list of users"""
    return await service.get_users(
        page=page,
        size=size,
        user_name=user_name,
        email=email,
        created_at=created_at,
    )


@users_controllers.get(
    "/users/{user_id}",
    response_model=Union[SuccessResponse[UserDetailResponse], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def get_user(
    user_id: str = Path(..., description="The ID of the user to get"),
    service: UserService = Depends(get_user_service),
    _: dict = Depends(AuthGuard(["admin"])),
) -> Union[SuccessResponse[UserDetailResponse], ErrorResponse]:
    """Get user by ID"""
    return await service.get_user(user_id)


@users_controllers.post(
    "/users",
    response_model=Union[SuccessResponse[UserResponse], ErrorResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_user(
    user_data: UserRegisterRequest = Body(...),
    service: UserService = Depends(get_user_service),
    _: dict = Depends(AuthGuard(["admin"])),
) -> Union[SuccessResponse[UserResponse], ErrorResponse]:
    """Create a new user"""
    return await service.create_user(user_data)


@users_controllers.put(
    "/users/{user_id}",
    response_model=Union[SuccessResponse[None], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def update_user(
    user_id: str = Path(..., description="The ID of the user to update"),
    request_data: UpdateUserRequest = Body(...),
    service: UserService = Depends(get_user_service),
    _: dict = Depends(AuthGuard(["admin"])),
) -> Union[SuccessResponse[None], ErrorResponse]:
    """Update user by email, phone number, user name, role, is_active"""
    return await service.update_user(user_id, request_data)


@users_controllers.post(
    "/users/me",
    response_model=Union[SuccessResponse[UpdateProfileResponse], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def update_current_user(
    request_data: UpdateProfileRequest,
    service: UserService = Depends(get_user_service),
    current_user: dict = Depends(AuthGuard(["admin", "user"])),
) -> Union[SuccessResponse[UserResponse], ErrorResponse]:
    """Update current user"""
    return await service.update_current_user(request_data, current_user["user_id"])


@users_controllers.post(
    "/users/delete",
    response_model=Union[SuccessResponse[None], ErrorResponse],
)
async def delete_users(
    request_data: UserDeleteRequest,
    service: UserService = Depends(get_user_service),
    _: dict = Depends(AuthGuard(["admin"])),
) -> Union[SuccessResponse[None], ErrorResponse]:
    """Delete users by ID"""
    return await service.delete_users(request_data)


# @users_controllers.status_user(
#     "/users/online",
#     response_model=Union[SuccessResponse[UserResponse], ErrorResponse],
#     status_code=status.HTTP_200_OK,
#     websocket_route=True,
# )
# async def check_user_online(
#     user_id: str,
#     service: UserService = Depends(get_user_service),
# ) -> Union[SuccessResponse[UserResponse], ErrorResponse]:
#     """Check user online"""
#     return await service.check_user_online(user_id)
