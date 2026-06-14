from datetime import datetime
import json
from app.core.dto import (
    ErrorResponse,
    PaginatedResponse,
    SuccessResponse,
)
from loguru import logger
from app.modules.users.schemas import (
    UpdateProfileRequest,
    UpdateProfileResponse,
    UserDeleteRequest,
    UserRegisterRequest,
    UpdateUserRequest,
    UserResponse,
    UserDetailResponse,
)
from fastapi import status
from app.core.utils import (
    error_response,
    paginated_response,
    success_response,
)
from app.modules.users.repositories import UserRepository
from app.modules.users.validators import (
    EMAIL_EXISTS,
    NO_FIELDS_TO_UPDATE,
    PHONE_NUMBER_EXISTS,
    USER_NAME_EXISTS,
    USER_NOT_FOUND,
    validate_user_register,
    validate_update_user,
)
from typing import Union


class UserService:

    def __init__(self, repository: UserRepository):
        self.repository = repository

    async def get_users(
        self,
        page: int = 1,
        size: int = 10,
        user_name: str = None,
        email: str = None,
        created_at: datetime = None,
    ) -> Union[PaginatedResponse[UserResponse], ErrorResponse]:
        try:
            total = await self.repository.get_total_users()
            users = await self.repository.get_users(
                page, size, user_name, email, created_at
            )
            return paginated_response(
                message="Users fetched successfully",
                code="USR_001",
                response_code=status.HTTP_200_OK,
                items=[UserResponse.model_validate(item) for item in users],
                total_items=total,
                page=page,
                page_size=size,
            )
        except Exception as e:
            logger.error(f"Error fetching users: {str(e)}")
            return error_response(
                message="Failed to fetch users",
                code="USR_002",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": str(e)}],
                details={"context": "get_users"},
            )

    async def get_user(
        self, user_id: str
    ) -> Union[SuccessResponse[UserDetailResponse], ErrorResponse]:
        try:
            user = await self.repository.get_user_by_id(user_id)
            if not user:
                return error_response(
                    message=USER_NOT_FOUND,
                    code="USR_003",
                    response_code=status.HTTP_404_NOT_FOUND,
                    errors=[{"field": "user_id", "message": USER_NOT_FOUND}],
                    details={"context": "get_user"},
                )
            return success_response(
                message="User fetched successfully",
                code="USR_004",
                response_code=status.HTTP_200_OK,
                data=UserDetailResponse.model_validate(dict(user)),
            )
        except Exception as e:
            logger.error(f"Error fetching user {user_id}: {e}")
            return error_response(
                message="Failed to fetch user",
                code="USR_005",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": str(e)}],
                details={"context": "get_user"},
            )

    async def create_user(
        self, user_data: UserRegisterRequest
    ) -> Union[SuccessResponse[UserResponse], ErrorResponse]:
        try:
            # Validate user data
            validation_error = validate_user_register(user_data)
            if validation_error:
                return validation_error

            # Check email exists
            existing_user = await self.repository.get_user_by_email(user_data.email)
            if existing_user:
                return error_response(
                    message=EMAIL_EXISTS,
                    code="USR_006",
                    errors=[{"field": "email", "message": EMAIL_EXISTS}],
                    details={"context": "create_user"},
                )

            # Create user
            user = await self.repository.create_user(
                user_name=user_data.user_name,
                email=user_data.email,
                password=user_data.password,
                phone_number=user_data.phone_number,
                role=user_data.role,
            )
            return success_response(
                message="User created successfully",
                code="USR_007",
                data=UserResponse.model_validate(user),
            )
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            return error_response(
                message="Failed to create user",
                code="USR_008",
                errors=[{"field": "system", "message": str(e)}],
                details={"context": "create_user"},
            )

    async def update_user(
        self, user_id: str, request_data: UpdateUserRequest
    ) -> Union[SuccessResponse[UserResponse], ErrorResponse]:
        try:
            error = await self._validate_update_user(user_id, request_data)
            if error:
                return error

            await self.repository.update_user_detail(
                request_data=request_data,
            )
            return success_response(
                message="User updated successfully",
                response_code=status.HTTP_200_OK,
                code="USR_012",
            )
        except Exception as e:
            logger.error(f"Error updating user: {e}")
            return error_response(
                success=False,
                message="Failed to update user",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code="USR_013",
                errors=[{"field": "system", "message": str(e)}],
                details={"context": "update_user"},
            )

    async def _validate_update_user(
        self, user_id: str, request_data: UpdateUserRequest
    ) -> Union[ErrorResponse, None]:
        if user_id is None:
            return error_response(
                message="User ID is required",
                code="USR_009",
                response_code=status.HTTP_400_BAD_REQUEST,
                errors=[{"field": "id", "message": "User ID is required"}],
                details={"context": "update_user"},
            )

        validation_error = validate_update_user(request_data)
        if validation_error:
            return validation_error

        user = await self.repository.get_user_by_id(user_id)
        if not user:
            return error_response(
                message="User not found",
                code="USR_014",
                response_code=status.HTTP_404_NOT_FOUND,
                errors=[{"field": "id", "message": "User not found"}],
                details={"context": "update_user"},
            )

        # Check uniqueness for user_name, email, phone_number
        if request_data.user_name is not None:
            existing_user = await self.repository.get_user_by_user_name(
                request_data.user_name
            )
            if existing_user and existing_user["id"] != user_id:
                return error_response(
                    message=USER_NAME_EXISTS,
                    code="USR_015",
                    response_code=status.HTTP_400_BAD_REQUEST,
                    errors=[{"field": "user_name", "message": USER_NAME_EXISTS}],
                    details={"context": "update_user"},
                )

        if request_data.email is not None:
            existing_user = await self.repository.get_user_by_email(request_data.email)
            if existing_user and existing_user["id"] != user_id:
                return error_response(
                    message=EMAIL_EXISTS,
                    code="USR_010",
                    response_code=status.HTTP_400_BAD_REQUEST,
                    errors=[{"field": "email", "message": EMAIL_EXISTS}],
                    details={"context": "update_user"},
                )

        if request_data.phone_number is not None:
            existing_user = await self.repository.get_user_by_phone_number(
                request_data.phone_number
            )
            if existing_user and existing_user["id"] != user_id:
                return error_response(
                    message=PHONE_NUMBER_EXISTS,
                    response_code=status.HTTP_400_BAD_REQUEST,
                    code="USR_015",
                    errors=[{"field": "phone_number", "message": PHONE_NUMBER_EXISTS}],
                    details={"context": "update_user"},
                )
        return None

    async def update_current_user(
        self, request_data: UpdateProfileRequest, user_id: str
    ) -> Union[SuccessResponse[UpdateProfileResponse], ErrorResponse]:
        try:
            user = await self.repository.get_user_by_id(user_id)
            if not user:
                return error_response(
                    success=False,
                    message=USER_NOT_FOUND,
                    response_code=status.HTTP_404_NOT_FOUND,
                    code="USR_022",
                    errors=[{"field": "user_id", "message": USER_NOT_FOUND}],
                    details={"context": "update_current_user"},
                )

            uniqueness_error = await self._check_profile_uniqueness(
                request_data, user_id
            )
            if uniqueness_error:
                return uniqueness_error

            update_fields = []
            update_values = []

            if request_data.user_name is not None:
                update_fields.append(f"user_name = ${len(update_values) + 1}")
                update_values.append(request_data.user_name)
            if request_data.email is not None:
                update_fields.append(f"email = ${len(update_values) + 1}")
                update_values.append(request_data.email)
            if request_data.phone_number is not None:
                update_fields.append(f"phone_number = ${len(update_values) + 1}")
                update_values.append(request_data.phone_number)

            if not update_fields:
                return error_response(
                    message=NO_FIELDS_TO_UPDATE,
                    response_code=status.HTTP_400_BAD_REQUEST,
                    code="USR_025",
                    errors=[{"field": "update", "message": NO_FIELDS_TO_UPDATE}],
                    details={"context": "update_current_user"},
                )

            updated_user = await self.repository.update_user(
                user_id=user_id,
                update_fields=update_fields,
                update_values=update_values,
            )
            
            return success_response(
                response_code=status.HTTP_200_OK,
                message="Profile updated successfully",
                code="USR_026",
                data=UpdateProfileResponse.model_validate(dict(updated_user)),
            )
        except Exception as e:
            logger.error(f"Error updating user {user_id}: {e}")
            return error_response(
                success=False,
                message="Failed to update user",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code="USR_027",
                errors=[{"field": "system", "message": str(e)}],
                details={"context": "update_current_user"},
            )

    async def _check_profile_uniqueness(
        self, request_data: UpdateProfileRequest, user_id: str
    ) -> Union[ErrorResponse, None]:
        # Check if user_name is already in use
        if request_data.user_name is not None:
            existing_user = await self.repository.get_user_by_user_name(
                request_data.user_name
            )
            if existing_user and str(existing_user["id"]) != user_id:
                return error_response(
                    success=False,
                    message=USER_NAME_EXISTS,
                    response_code=status.HTTP_400_BAD_REQUEST,
                    code="USR_023",
                    errors=[{"field": "user_name", "message": USER_NAME_EXISTS}],
                    details={"context": "update_current_user"},
                )
        # Check if email is already in use
        if request_data.email is not None:
            existing_user = await self.repository.get_user_by_email(request_data.email)
            if existing_user and str(existing_user["id"]) != user_id:
                return error_response(
                    success=False,
                    message=EMAIL_EXISTS,
                    response_code=status.HTTP_400_BAD_REQUEST,
                    code="USR_023",
                    errors=[{"field": "email", "message": EMAIL_EXISTS}],
                    details={"context": "update_current_user"},
                )
        # Check if phone number is already in use
        if request_data.phone_number is not None:
            existing_user = await self.repository.get_user_by_phone_number(
                request_data.phone_number
            )
            if existing_user and str(existing_user["id"]) != user_id:
                return error_response(
                    success=False,
                    message=PHONE_NUMBER_EXISTS,
                    response_code=status.HTTP_400_BAD_REQUEST,
                    code="USR_023",
                    errors=[{"field": "phone_number", "message": PHONE_NUMBER_EXISTS}],
                    details={"context": "update_current_user"},
                )
        return None

    async def delete_users(
        self, request_data: UserDeleteRequest
    ) -> Union[SuccessResponse[None], ErrorResponse]:
        try:
            await self.repository.delete_users(request_data.user_ids)
            return SuccessResponse(
                success=True,
                message="Users deleted successfully",
                code="USR_028",
                response_code=status.HTTP_200_OK,
            )
        except Exception as e:
            logger.error(f"Error deleting users {request_data.user_ids}: {e}")
            return error_response(
                message="Failed to delete users",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code="USR_029",
                errors=[{"field": "system", "message": str(e)}],
                details={"context": "delete_users"},
            )

    async def check_user_online(
        self, user_id: str
    ) -> Union[SuccessResponse[UserResponse], ErrorResponse]:
        try:
            user = await self.repository.get_user_by_id(user_id)
            if not user:
                return error_response(
                    message=USER_NOT_FOUND,
                    response_code=status.HTTP_404_NOT_FOUND,
                    code="USR_030",
                    errors=[{"field": "user_id", "message": USER_NOT_FOUND}],
                    details={"context": "check_user_online"},
                )
            return success_response(
                message="User is online",
                response_code=status.HTTP_200_OK,
                code="USR_031",
                data=UserResponse.model_validate(user),
            )
        except Exception as e:
            logger.error(f"Error checking user online {user_id}: {e}")
            return error_response(
                message="Failed to check user online",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code="USR_032",
                errors=[{"field": "system", "message": str(e)}],
                details={"context": "check_user_online"},
            )