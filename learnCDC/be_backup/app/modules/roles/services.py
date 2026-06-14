from typing import Union
from fastapi import Request
from app.core.dto import ErrorResponse, SuccessResponse
from app.modules.roles.repositories import RoleRepository
from app.modules.roles.schemas import (
    RoleCreate, 
    RoleUpdate, 
    RoleResponse,
    UserRoleCreate,
    UserRoleResponse
)
from app.core.utils import success_response, error_response
from app.modules.roles.validators import (
    validate_role_create,
    validate_role_update
)
from uuid import UUID
from fastapi import status
from loguru import logger


class RoleService:
    def __init__(self, repository: RoleRepository, request: Request):
        self.repository = repository
        self.request = request

    async def create_role(
        self, role_data: RoleCreate
    ) -> Union[SuccessResponse[RoleResponse], ErrorResponse]:
        """Create a new role"""
        logger.debug(f"Creating role: {role_data.name}")
        
        try:
            # Validate input data
            validation_errors = validate_role_create(role_data)
            if validation_errors:
                return validation_errors

            # Check if role already exists
            existing = await self.repository.get_role_by_name(role_data.name)
            if existing:
                return error_response(
                    message="Role already exists",
                    code="ROLE_001",
                    response_code=status.HTTP_400_BAD_REQUEST,
                    errors=[{"field": "name", "message": "Role name already exists"}]
                )

            # Create role
            role = await self.repository.create_role(role_data)
            if not role:
                return error_response(
                    message="Failed to create role",
                    code="ROLE_002",
                    response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    errors=[{"field": "system", "message": "Database error"}]
                )

            response = RoleResponse(**role)
            return success_response(
                message="Role created successfully",
                code="ROLE_003",
                response_code=status.HTTP_201_CREATED,
                data=response.model_dump()
            )

        except Exception as e:
            logger.error(f"Error creating role: {e}")
            return error_response(
                message="Failed to create role",
                code="ROLE_004",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": "Internal server error"}]
            )

    async def get_role(
        self, role_id: UUID
    ) -> Union[SuccessResponse[RoleResponse], ErrorResponse]:
        """Get role by ID"""
        logger.debug(f"Getting role: {role_id}")
        
        try:
            role = await self.repository.get_role_by_id(role_id)
            if not role:
                return error_response(
                    message="Role not found",
                    code="ROLE_005",
                    response_code=status.HTTP_404_NOT_FOUND,
                    errors=[{"field": "id", "message": "Role not found"}]
                )

            response = RoleResponse(**role)
            return success_response(
                message="Role retrieved successfully",
                code="ROLE_006",
                response_code=status.HTTP_200_OK,
                data=response.model_dump()
            )

        except Exception as e:
            logger.error(f"Error getting role: {e}")
            return error_response(
                message="Failed to get role",
                code="ROLE_007",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": "Internal server error"}]
            )

    async def get_roles(
        self, page: int = 1, limit: int = 10
    ) -> Union[SuccessResponse[dict], ErrorResponse]:
        """Get roles with pagination"""
        logger.debug(f"Getting roles - page: {page}, limit: {limit}")
        
        try:
            # Validate pagination
            if page < 1:
                page = 1
            if limit < 1 or limit > 100:
                limit = 10

            roles = await self.repository.get_roles(page, limit)
            total_count = await self.repository.get_role_count()
            
            total_pages = (total_count + limit - 1) // limit

            response_data = {
                "roles": [RoleResponse(**r).model_dump() for r in roles],
                "pagination": {
                    "current_page": page,
                    "total_pages": total_pages,
                    "total_count": total_count,
                    "limit": limit,
                    "has_next": page < total_pages,
                    "has_prev": page > 1
                }
            }

            return success_response(
                message="Roles retrieved successfully",
                code="ROLE_008",
                response_code=status.HTTP_200_OK,
                data=response_data
            )

        except Exception as e:
            logger.error(f"Error getting roles: {e}")
            return error_response(
                message="Failed to get roles",
                code="ROLE_009",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": "Internal server error"}]
            )

    async def update_role(
        self, role_id: UUID, update_data: RoleUpdate
    ) -> Union[SuccessResponse[RoleResponse], ErrorResponse]:
        """Update role"""
        logger.debug(f"Updating role: {role_id}")
        
        try:
            # Validate input data
            validation_errors = validate_role_update(update_data)
            if validation_errors:
                return validation_errors

            # Check if role exists
            existing = await self.repository.get_role_by_id(role_id)
            if not existing:
                return error_response(
                    message="Role not found",
                    code="ROLE_010",
                    response_code=status.HTTP_404_NOT_FOUND,
                    errors=[{"field": "id", "message": "Role not found"}]
                )

            # Check if new name already exists (if name is being updated)
            if update_data.name and update_data.name != existing["name"]:
                name_exists = await self.repository.get_role_by_name(update_data.name)
                if name_exists:
                    return error_response(
                        message="Role name already exists",
                        code="ROLE_011",
                        response_code=status.HTTP_400_BAD_REQUEST,
                        errors=[{"field": "name", "message": "Role name already exists"}]
                    )

            # Update role
            update_dict = update_data.model_dump(exclude_unset=True)
            updated_role = await self.repository.update_role(role_id, update_dict)

            if not updated_role:
                return error_response(
                    message="Failed to update role",
                    code="ROLE_012",
                    response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    errors=[{"field": "system", "message": "Database error"}]
                )

            response = RoleResponse(**updated_role)
            return success_response(
                message="Role updated successfully",
                code="ROLE_013",
                response_code=status.HTTP_200_OK,
                data=response.model_dump()
            )

        except Exception as e:
            logger.error(f"Error updating role: {e}")
            return error_response(
                message="Failed to update role",
                code="ROLE_014",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": "Internal server error"}]
            )

    async def delete_role(
        self, role_id: UUID
    ) -> Union[SuccessResponse[None], ErrorResponse]:
        """Delete role"""
        logger.debug(f"Deleting role: {role_id}")
        
        try:
            # Check if role exists
            existing = await self.repository.get_role_by_id(role_id)
            if not existing:
                return error_response(
                    message="Role not found",
                    code="ROLE_015",
                    response_code=status.HTTP_404_NOT_FOUND,
                    errors=[{"field": "id", "message": "Role not found"}]
                )

            # Check if role is in use
            users_with_role = await self.repository.get_users_with_role(role_id)
            if users_with_role:
                return error_response(
                    message="Cannot delete role that is assigned to users",
                    code="ROLE_016",
                    response_code=status.HTTP_400_BAD_REQUEST,
                    errors=[{"field": "id", "message": "Role is in use"}]
                )

            # Delete role
            success = await self.repository.delete_role(role_id)
            if not success:
                return error_response(
                    message="Failed to delete role",
                    code="ROLE_017",
                    response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    errors=[{"field": "system", "message": "Database error"}]
                )

            return success_response(
                message="Role deleted successfully",
                code="ROLE_018",
                response_code=status.HTTP_200_OK,
                data=None
            )

        except Exception as e:
            logger.error(f"Error deleting role: {e}")
            return error_response(
                message="Failed to delete role",
                code="ROLE_019",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": "Internal server error"}]
            )

    async def assign_role_to_user(
        self, user_role_data: UserRoleCreate
    ) -> Union[SuccessResponse[UserRoleResponse], ErrorResponse]:
        """Assign role to user (replace existing roles if any)."""
        logger.debug(f"Assigning role {user_role_data.role_id} to user {user_role_data.user_id}")

        try:
            # Replace all existing roles with the new one
            user_role = await self.repository.assign_role_to_user(user_role_data)
            if not user_role:
                return error_response(
                    message="Failed to assign role to user",
                    code="ROLE_021",
                    response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    errors=[{"field": "system", "message": "Database error"}]
                )

            response = UserRoleResponse(**user_role)
            return success_response(
                message="Role assigned to user successfully",
                code="ROLE_022",
                response_code=status.HTTP_201_CREATED,
                data=response.model_dump()
            )

        except Exception as e:
            logger.error(f"Error assigning role to user: {e}")
            return error_response(
                message="Failed to assign role to user",
                code="ROLE_023",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": "Internal server error"}]
            )

    async def remove_role_from_user(
        self, user_id: UUID, role_id: UUID
    ) -> Union[SuccessResponse[None], ErrorResponse]:
        """Remove role from user"""
        logger.debug(f"Removing role {role_id} from user {user_id}")
        
        try:
            # Check if user has this role
            existing = await self.repository.check_user_role(user_id, role_id)
            if not existing:
                return error_response(
                    message="User does not have this role",
                    code="ROLE_024",
                    response_code=status.HTTP_404_NOT_FOUND,
                    errors=[{"field": "role_id", "message": "Role not assigned"}]
                )

            # Remove role
            success = await self.repository.remove_role_from_user(user_id, role_id)
            if not success:
                return error_response(
                    message="Failed to remove role from user",
                    code="ROLE_025",
                    response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    errors=[{"field": "system", "message": "Database error"}]
                )

            return success_response(
                message="Role removed from user successfully",
                code="ROLE_026",
                response_code=status.HTTP_200_OK,
                data=None
            )

        except Exception as e:
            logger.error(f"Error removing role from user: {e}")
            return error_response(
                message="Failed to remove role from user",
                code="ROLE_027",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": "Internal server error"}]
            )

    async def get_user_roles(
        self, user_id: UUID
    ) -> Union[SuccessResponse[list], ErrorResponse]:
        """Get user roles"""
        logger.debug(f"Getting roles for user: {user_id}")
        
        try:
            user_roles = await self.repository.get_user_roles(user_id)

            response_data = [UserRoleResponse(**ur).model_dump() for ur in user_roles]

            return success_response(
                message="User roles retrieved successfully",
                code="ROLE_028",
                response_code=status.HTTP_200_OK,
                data=response_data
            )

        except Exception as e:
            logger.error(f"Error getting user roles: {e}")
            return error_response(
                message="Failed to get user roles",
                code="ROLE_029",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": "Internal server error"}]
            )

    async def get_role_users(
        self, role_id: UUID, page: int = 1, limit: int = 10
    ) -> Union[SuccessResponse[dict], ErrorResponse]:
        """Get users with specific role"""
        logger.debug(f"Getting users with role: {role_id}")
        
        try:
            # Validate pagination
            if page < 1:
                page = 1
            if limit < 1 or limit > 100:
                limit = 10

            users = await self.repository.get_role_users(role_id, page, limit)
            total_count = await self.repository.get_role_user_count(role_id)
            
            total_pages = (total_count + limit - 1) // limit

            response_data = {
                "users": users,
                "pagination": {
                    "current_page": page,
                    "total_pages": total_pages,
                    "total_count": total_count,
                    "limit": limit,
                    "has_next": page < total_pages,
                    "has_prev": page > 1
                }
            }

            return success_response(
                message="Role users retrieved successfully",
                code="ROLE_030",
                response_code=status.HTTP_200_OK,
                data=response_data
            )

        except Exception as e:
            logger.error(f"Error getting role users: {e}")
            return error_response(
                message="Failed to get role users",
                code="ROLE_031",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": "Internal server error"}]
            )
