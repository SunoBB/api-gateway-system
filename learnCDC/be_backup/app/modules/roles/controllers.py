from typing import Union
from fastapi import Request, Query
from fastapi import APIRouter, Depends, Path, Body, status
from app.core.database import get_postgres
from app.core.dto import ErrorResponse, SuccessResponse
from asyncpg import Pool
from app.modules.roles.repositories import RoleRepository
from app.modules.roles.schemas import (
    UserRoleCreate, 
    UserRoleResponse,
    RoleCreate,
    RoleUpdate,
    RoleResponse
)
from app.modules.roles.services import RoleService
from app.deps.auth import AuthGuard
from uuid import UUID

user_roles_controllers = APIRouter()



def get_role_repository(pool: Pool = Depends(get_postgres)):
    return RoleRepository(pool)


def get_role_service(
    request: Request,
    repository: RoleRepository = Depends(get_role_repository),
):
    return RoleService(repository, request)


# =============================================
# ROLE MANAGEMENT ENDPOINTS
# =============================================

@user_roles_controllers.get(
    "/roles",
    response_model=Union[SuccessResponse[dict], ErrorResponse],
    status_code=status.HTTP_200_OK,
    summary="Get list of roles",
    description="Get paginated list of all roles. Admin only endpoint for admin panel."
)
async def get_roles(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    service: RoleService = Depends(get_role_service),
    _: dict = Depends(AuthGuard(["admin"])),
) -> Union[SuccessResponse[dict], ErrorResponse]:
    """
    Get paginated list of all roles.
    
    **Admin only endpoint** - Used in admin panel for role management.
    
    Args:
        page: Page number (default: 1)
        limit: Items per page (default: 10, max: 100)
        
    Returns:
        Success response with paginated list of roles
        
    Raises:
        403: Insufficient permissions (not admin)
        500: Internal server error
    """
    return await service.get_roles(page, limit)


@user_roles_controllers.post(
    "/roles",
    response_model=Union[SuccessResponse[RoleResponse], ErrorResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create new role",
    description="Create a new role. Admin only endpoint for role creation form."
)
async def create_role(
    role_data: RoleCreate = Body(..., description="Role data to create"),
    service: RoleService = Depends(get_role_service),
    _: dict = Depends(AuthGuard(["admin"])),
) -> Union[SuccessResponse[RoleResponse], ErrorResponse]:
    """
    Create a new role.
    
    **Admin only endpoint** - Used in admin panel for creating new roles.
    
    Args:
        role_data: Contains role name and other properties
        
    Returns:
        Success response with created role information
        
    Raises:
        400: Role name already exists or validation error
        403: Insufficient permissions (not admin)
        500: Internal server error
    """
    return await service.create_role(role_data)


@user_roles_controllers.patch(
    "/roles/{role_id}",
    response_model=Union[SuccessResponse[RoleResponse], ErrorResponse],
    status_code=status.HTTP_200_OK,
    summary="Update role name",
    description="Update role information. Admin only endpoint for role edit form."
)
async def update_role(
    role_id: UUID = Path(..., description="The ID of the role to update"),
    role_data: RoleUpdate = Body(..., description="Role data to update"),
    service: RoleService = Depends(get_role_service),
    _: dict = Depends(AuthGuard(["admin"])),
) -> Union[SuccessResponse[RoleResponse], ErrorResponse]:
    """
    Update role information.
    
    **Admin only endpoint** - Used in admin panel for editing roles.
    
    Args:
        role_id: UUID of the role to update
        role_data: Contains updated role information
        
    Returns:
        Success response with updated role information
        
    Raises:
        400: Role name already exists or validation error
        404: Role not found
        403: Insufficient permissions (not admin)
        500: Internal server error
    """
    return await service.update_role(role_id, role_data)


@user_roles_controllers.delete(
    "/roles/{role_id}",
    response_model=Union[SuccessResponse[None], ErrorResponse],
    status_code=status.HTTP_200_OK,
    summary="Delete role",
    description="Delete a role. Admin only endpoint for delete button in role list."
)
async def delete_role(
    role_id: UUID = Path(..., description="The ID of the role to delete"),
    service: RoleService = Depends(get_role_service),
    _: dict = Depends(AuthGuard(["admin"])),
) -> Union[SuccessResponse[None], ErrorResponse]:
    """
    Delete a role.
    
    **Admin only endpoint** - Used in admin panel for deleting roles.
    
    Args:
        role_id: UUID of the role to delete
        
    Returns:
        Success response with no data
        
    Raises:
        400: Role is assigned to users and cannot be deleted
        404: Role not found
        403: Insufficient permissions (not admin)
        500: Internal server error
    """
    return await service.delete_role(role_id)


# =============================================
# USER-ROLE MANAGEMENT ENDPOINTS
# =============================================


@user_roles_controllers.post(
    "/user-roles",
    response_model=Union[SuccessResponse[UserRoleResponse], ErrorResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Assign role to user",
    description="Assign a role to a user. Admin only endpoint for user management interface."
)
async def assign_role_to_user(
    user_role_data: UserRoleCreate = Body(..., description="User and role IDs to assign"),
    service: RoleService = Depends(get_role_service),
    _: dict = Depends(AuthGuard(["admin"])),
) -> Union[SuccessResponse[UserRoleResponse], ErrorResponse]:
    """
    Assign a role to a user.
    
    **Admin only endpoint** - Used in admin interface for user management.
    
    Args:
        user_role_data: Contains user_id and role_id to assign
        
    Returns:
        Success response with assigned user role information
        
    Raises:
        400: User already has this role
        404: User or role not found
        403: Insufficient permissions (not admin)
        500: Internal server error
    """
    return await service.assign_role_to_user(user_role_data)


@user_roles_controllers.get(
    "/user-roles/{user_id}",
    response_model=Union[SuccessResponse[list[UserRoleResponse]], ErrorResponse],
    status_code=status.HTTP_200_OK,
    summary="Get user roles",
    description="Get all roles assigned to a specific user. Admin only endpoint for displaying user roles."
)
async def get_user_roles(
    user_id: UUID = Path(..., description="The ID of the user to get roles for"),
    service: RoleService = Depends(get_role_service),
    _: dict = Depends(AuthGuard(["admin"])),
) -> Union[SuccessResponse[list[UserRoleResponse]], ErrorResponse]:
    """
    Get all roles assigned to a specific user.
    
    **Admin only endpoint** - Used when viewing user details in admin interface.
    
    Args:
        user_id: UUID of the user to get roles for
        
    Returns:
        Success response with list of user roles
        
    Raises:
        404: User not found
        403: Insufficient permissions (not admin)
        500: Internal server error
    """
    return await service.get_user_roles(user_id)


@user_roles_controllers.delete(
    "/user-roles/{user_id}/{role_id}",
    response_model=Union[SuccessResponse[None], ErrorResponse],
    status_code=status.HTTP_200_OK,
    summary="Remove role from user",
    description="Remove a specific role from a user. Admin only endpoint for user management interface."
)
async def remove_role_from_user(
    user_id: UUID = Path(..., description="The ID of the user to remove role from"),
    role_id: UUID = Path(..., description="The ID of the role to remove"),
    service: RoleService = Depends(get_role_service),
    _: dict = Depends(AuthGuard(["admin"])),
) -> Union[SuccessResponse[None], ErrorResponse]:
    """
    Remove a specific role from a user.
    
    **Admin only endpoint** - Used in admin interface for removing user roles.
    
    Args:
        user_id: UUID of the user to remove role from
        role_id: UUID of the role to remove
        
    Returns:
        Success response with no data
        
    Raises:
        404: User doesn't have this role or user/role not found
        403: Insufficient permissions (not admin)
        500: Internal server error
    """
    return await service.remove_role_from_user(user_id, role_id)