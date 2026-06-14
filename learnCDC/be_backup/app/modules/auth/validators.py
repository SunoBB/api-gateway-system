from app.core.utils import error_response
from app.modules.auth.schemas import (
    ChangePasswordRequest,
    RefreshTokenRequest,
    UserLoginRequest,
    UserRegisterRequest,
)
from fastapi import status
from typing import Optional
import re
from app.core.dto import ErrorResponse

PASSWORD_MUST_CONTAIN_NUMBER = "password must contain at least one number"
PASSWORD_MUST_CONTAIN_LOWERCASE = "password must contain at least one lowercase letter"
PASSWORD_MUST_CONTAIN_UPPERCASE = "password must contain at least one uppercase letter"
PASSWORD_MUST_CONTAIN_SPECIAL = "password must contain at least one special character"
PASSWORD_MIN_LENGTH = "password must be at least 8 characters"

PASSWORD_LOWERCASE_PATTERN = r"[a-z]"
PASSWORD_UPPERCASE_PATTERN = r"[A-Z]"
PASSWORD_NUMBER_PATTERN = r"\d"
PASSWORD_SPECIAL_PATTERN = r'[!@#$%^&*(),.?":{}|<>]'

VALIDATION_FAILED = "Validation failed"


def validate_user_register(user: UserRegisterRequest) -> Optional[ErrorResponse]:
    validation_errors = []

    # Validate username
    if len(user.user_name) < 3:
        validation_errors.append(
            {"field": "user_name", "message": "username must be at least 3 characters"}
        )
    elif len(user.user_name) > 30:
        validation_errors.append(
            {"field": "user_name", "message": "username cannot exceed 30 characters"}
        )
    elif not re.match(r"^\w+$", user.user_name):
        validation_errors.append(
            {
                "field": "user_name",
                "message": "username can only contain letters, numbers, and underscores",
            }
        )

    # Validate password
    if len(user.password) < 8:
        validation_errors.append({"field": "password", "message": PASSWORD_MIN_LENGTH})
    elif not re.search(PASSWORD_UPPERCASE_PATTERN, user.password):
        validation_errors.append(
            {"field": "password", "message": PASSWORD_MUST_CONTAIN_UPPERCASE}
        )
    elif not re.search(PASSWORD_LOWERCASE_PATTERN, user.password):
        validation_errors.append(
            {"field": "password", "message": PASSWORD_MUST_CONTAIN_LOWERCASE}
        )
    elif not re.search(PASSWORD_NUMBER_PATTERN, user.password):
        validation_errors.append(
            {"field": "password", "message": PASSWORD_MUST_CONTAIN_NUMBER}
        )
    elif not re.search(PASSWORD_SPECIAL_PATTERN, user.password):
        validation_errors.append(
            {"field": "password", "message": PASSWORD_MUST_CONTAIN_SPECIAL}
        )

    # Validate password confirmation
    if user.password != user.password_confirm:
        validation_errors.append(
            {"field": "password_confirm", "message": "passwords do not match"}
        )

    # Validate Vietnamese phone number
    vietnamese_phone_pattern = r"^(0|\+84)(\d{9}|\d{10})$"
    if not re.match(vietnamese_phone_pattern, user.phone_number):
        validation_errors.append(
            {
                "field": "phone_number",
                "message": "invalid Vietnamese phone number format",
            }
        )

    if validation_errors:
        return error_response(
            message=VALIDATION_FAILED,
            code="AUTH_000",
            response_code=status.HTTP_400_BAD_REQUEST,
            errors=validation_errors,
            details={"context": "register"},
        )

    return None


def validate_user_login(user: UserLoginRequest) -> Optional[ErrorResponse]:
    validation_errors = []

    # Validate username
    if len(user.user_name) < 3:
        validation_errors.append(
            {"field": "user_name", "message": "username must be at least 3 characters"}
        )
    elif len(user.user_name) > 30:
        validation_errors.append(
            {"field": "user_name", "message": "username cannot exceed 30 characters"}
        )
    elif not re.match(r"^\w+$", user.user_name):
        validation_errors.append(
            {
                "field": "user_name",
                "message": "username can only contain letters, numbers, and underscores",
            }
        )

    # Validate password
    if len(user.password) < 8:
        validation_errors.append({"field": "password", "message": PASSWORD_MIN_LENGTH})
    elif not re.search(PASSWORD_UPPERCASE_PATTERN, user.password):
        validation_errors.append(
            {"field": "password", "message": PASSWORD_MUST_CONTAIN_UPPERCASE}
        )
    elif not re.search(PASSWORD_LOWERCASE_PATTERN, user.password):
        validation_errors.append(
            {"field": "password", "message": PASSWORD_MUST_CONTAIN_LOWERCASE}
        )
    elif not re.search(PASSWORD_NUMBER_PATTERN, user.password):
        validation_errors.append(
            {"field": "password", "message": PASSWORD_MUST_CONTAIN_NUMBER}
        )
    elif not re.search(PASSWORD_SPECIAL_PATTERN, user.password):
        validation_errors.append(
            {"field": "password", "message": PASSWORD_MUST_CONTAIN_SPECIAL}
        )

    if validation_errors:
        return error_response(
            message=VALIDATION_FAILED,
            code="AUTH_000",
            response_code=status.HTTP_400_BAD_REQUEST,
            errors=validation_errors,
            details={"context": "login"},
        )

    return None


def validate_change_password(user: ChangePasswordRequest) -> Optional[ErrorResponse]:
    validation_errors = []
    # Validate password
    if len(user.new_password) < 8:
        validation_errors.append({"field": "password", "message": PASSWORD_MIN_LENGTH})
    elif not re.search(PASSWORD_UPPERCASE_PATTERN, user.new_password):
        validation_errors.append(
            {"field": "password", "message": PASSWORD_MUST_CONTAIN_UPPERCASE}
        )
    elif not re.search(PASSWORD_LOWERCASE_PATTERN, user.new_password):
        validation_errors.append(
            {"field": "password", "message": PASSWORD_MUST_CONTAIN_LOWERCASE}
        )
    elif not re.search(PASSWORD_NUMBER_PATTERN, user.new_password):
        validation_errors.append(
            {"field": "password", "message": PASSWORD_MUST_CONTAIN_NUMBER}
        )
    elif not re.search(PASSWORD_SPECIAL_PATTERN, user.new_password):
        validation_errors.append(
            {"field": "password", "message": PASSWORD_MUST_CONTAIN_SPECIAL}
        )

    if user.new_password != user.password_confirm:
        validation_errors.append(
            {"field": "password_confirm", "message": "passwords do not match"}
        )

    if validation_errors:
        return error_response(
            message=VALIDATION_FAILED,
            code="AUTH_000",
            response_code=status.HTTP_400_BAD_REQUEST,
            details={"context": "change_password"},
            errors=validation_errors,
        )
    return None


def validate_refresh_token(token_data: RefreshTokenRequest) -> Optional[ErrorResponse]:
    validation_errors = []

    if not token_data.refresh_token:
        validation_errors.append(
            {"field": "refresh_token", "message": "refresh token is required"}
        )
    elif not isinstance(token_data.refresh_token, str):
        validation_errors.append(
            {"field": "refresh_token", "message": "refresh token must be a string"}
        )
    elif len(token_data.refresh_token.split(".")) != 3:
        validation_errors.append(
            {"field": "refresh_token", "message": "invalid JWT format"}
        )

    if validation_errors:
        return error_response(
            message=VALIDATION_FAILED,
            code="AUTH_000",
            response_code=status.HTTP_400_BAD_REQUEST,
            errors=validation_errors,
            details={"context": "refresh_token"},
        )
    return None


def validate_get_all_user(page_number: any, page_size: any) -> Optional[ErrorResponse]:
    validation_errors = []

    # Validate page_number
    if not isinstance(page_number, int):
        try:
            page_number = int(page_number)
        except (ValueError, TypeError):
            validation_errors.append(
                {"field": "page_number", "message": "page number must be an integer"}
            )

    if isinstance(page_number, int) and page_number < 1:
        validation_errors.append(
            {"field": "page_number", "message": "page number must be at least 1"}
        )

    # Validate page_size
    if not isinstance(page_size, int):
        try:
            page_size = int(page_size)
        except (ValueError, TypeError):
            validation_errors.append(
                {"field": "page_size", "message": "page size must be an integer"}
            )

    if isinstance(page_size, int) and (page_size < 1 or page_size > 100):
        validation_errors.append(
            {"field": "page_size", "message": "page size must be between 1 and 100"}
        )

    if validation_errors:
        return error_response(
            message="Invalid pagination parameters",
            code="AUTH_000",
            response_code=status.HTTP_400_BAD_REQUEST,
            details={"context": "get_all_user"},
            errors=validation_errors,
        )
    return None


def validate_get_user_by_id(user_id: str) -> Optional[ErrorResponse]:
    validation_errors = []

    if not user_id:
        validation_errors.append({"field": "user_id", "message": "user id is required"})
    elif not re.match(
        r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
        user_id.lower(),
    ):
        validation_errors.append({"field": "user_id", "message": "invalid UUID format"})

    if validation_errors:
        return error_response(
            message=VALIDATION_FAILED,
            code="AUTH_000",
            response_code=status.HTTP_400_BAD_REQUEST,
            errors=validation_errors,
            details={"context": "get_user_by_id"},
        )
    return None


def validate_forget_password(email: str) -> Optional[ErrorResponse]:
    validation_errors = []

    if not email:
        validation_errors.append({"field": "email", "message": "email is required"})

    if validation_errors:
        return error_response(
            message=VALIDATION_FAILED,
            code="AUTH_000",
            response_code=status.HTTP_400_BAD_REQUEST,
            errors=validation_errors,
            details={"context": "forget_password"},
        )
    return None


def validate_reset_password(
    password: str, password_confirm: str, email: str
) -> Optional[ErrorResponse]:
    validation_errors = []

    def validate_password(pw: str):
        if len(pw) < 8:
            validation_errors.append(
                {
                    "field": "password",
                    "message": "Password must be at least 8 characters",
                }
            )
        elif not re.search(PASSWORD_UPPERCASE_PATTERN, pw):
            validation_errors.append(
                {"field": "password", "message": PASSWORD_MUST_CONTAIN_UPPERCASE}
            )
        elif not re.search(PASSWORD_LOWERCASE_PATTERN, pw):
            validation_errors.append(
                {"field": "password", "message": PASSWORD_MUST_CONTAIN_LOWERCASE}
            )
        elif not re.search(PASSWORD_NUMBER_PATTERN, pw):
            validation_errors.append(
                {"field": "password", "message": PASSWORD_MUST_CONTAIN_NUMBER}
            )
        elif not re.search(PASSWORD_SPECIAL_PATTERN, pw):
            validation_errors.append(
                {"field": "password", "message": PASSWORD_MUST_CONTAIN_SPECIAL}
            )

    validate_password(password)

    if password != password_confirm:
        validation_errors.append(
            {"field": "password_confirm", "message": "Passwords do not match"}
        )
    if not email:
        validation_errors.append({"field": "email", "message": "email is required"})

    if validation_errors:
        return error_response(
            message=VALIDATION_FAILED,
            code="AUTH_000",
            response_code=status.HTTP_400_BAD_REQUEST,
            errors=validation_errors,
            details={"context": "reset_password"},
        )

    return None
