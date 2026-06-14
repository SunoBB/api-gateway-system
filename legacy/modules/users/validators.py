from pydantic import validate_email
from app.core.utils import error_response
from app.modules.users.schemas import (
    UserRegisterRequest,
    UpdateUserRequest,
    UpdateProfileRequest,
    LockUserRequest,
    UnlockUserRequest,
)
from typing import Optional
import re
from app.core.dto import ErrorResponse

# Password validation messages
PASSWORD_MUST_CONTAIN_NUMBER = "password must contain at least one number"
PASSWORD_MUST_CONTAIN_LOWERCASE = "password must contain at least one lowercase letter"
PASSWORD_MUST_CONTAIN_UPPERCASE = "password must contain at least one uppercase letter"
PASSWORD_MUST_CONTAIN_SPECIAL = "password must contain at least one special character"
PASSWORD_MIN_LENGTH = "password must be at least 8 characters"

# Password validation patterns
PASSWORD_LOWERCASE_PATTERN = r"[a-z]"
PASSWORD_UPPERCASE_PATTERN = r"[A-Z]"
PASSWORD_NUMBER_PATTERN = r"\d"
PASSWORD_SPECIAL_PATTERN = r'[!@#$%^&*(),.?":{}|<>]'

# Email validation pattern
EMAIL_PATTERN = r"[^@]+@[^@]+\.[^@]+"

# General messages
VALIDATION_FAILED = "Validation failed"
USERNAME_MIN_LENGTH = "username must be at least 3 characters"
USERNAME_MAX_LENGTH = "username cannot exceed 30 characters"
USERNAME_PATTERN = "username can only contain letters, numbers, and underscores"
INVALID_EMAIL = "invalid email format"
INVALID_PHONE = "invalid Vietnamese phone number format"
USER_NOT_FOUND = "User not found"
EMAIL_EXISTS = "Email already exists"

USER_NOT_FOUND = "User not found"
EMAIL_EXISTS = "Email already exists"
PASSWORDS_NOT_MATCH = "Passwords do not match"
USER_ALREADY_LOCKED = "User is already locked"
USER_NOT_LOCKED = "User is not locked"
NO_FIELDS_TO_UPDATE = "No fields to update"
PHONE_NUMBER_EXISTS = "Phone number already exists"
USER_NAME_EXISTS = "User name already exists"


def validate_user_register(user: UserRegisterRequest) -> Optional[ErrorResponse]:
    validation_errors = []

    # Validate username
    if len(user.user_name) < 3:
        validation_errors.append({"field": "user_name", "message": USERNAME_MIN_LENGTH})
    elif len(user.user_name) > 30:
        validation_errors.append({"field": "user_name", "message": USERNAME_MAX_LENGTH})
    elif not re.match(r"^\w+$", user.user_name):
        validation_errors.append({"field": "user_name", "message": USERNAME_PATTERN})

    # Validate email
    if not re.match(EMAIL_PATTERN, user.email):
        validation_errors.append({"field": "email", "message": INVALID_EMAIL})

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
        validation_errors.append({"field": "phone_number", "message": INVALID_PHONE})

    if validation_errors:
        return error_response(
            message=VALIDATION_FAILED,
            code="USR_022",
            errors=validation_errors,
            details={"context": "validate_user_register"},
        )

    return None


def validate_username(username: str) -> Optional[str]:
    if len(username) < 3:
        return USERNAME_MIN_LENGTH
    if len(username) > 30:
        return USERNAME_MAX_LENGTH
    if not re.match(r"^\w+$", username):
        return USERNAME_PATTERN
    return None


def validate_phone(phone: str) -> Optional[str]:
    vietnamese_phone_pattern = r"^(0|\+84)(\d{9}|\d{10})$"
    if not re.match(vietnamese_phone_pattern, phone):
        return INVALID_PHONE
    return None


def validate_update_profile(user: UpdateProfileRequest) -> Optional[ErrorResponse]:
    validation_errors = []

    if user.user_name is not None:
        if error := validate_username(user.user_name):
            validation_errors.append({"field": "user_name", "message": error})

    if user.email is not None and not re.match(EMAIL_PATTERN, user.email):
        validation_errors.append({"field": "email", "message": INVALID_EMAIL})

    if user.phone_number is not None:
        if error := validate_phone(user.phone_number):
            validation_errors.append({"field": "phone_number", "message": error})

    if validation_errors:
        return error_response(
            message=VALIDATION_FAILED,
            code="USR_028",
            errors=validation_errors,
            details={"context": "validate_update_profile"},
        )

    return None


def _validate_user_fields(user: UpdateUserRequest) -> list:
    """Helper function to validate basic user fields"""
    validation_errors = []

    if user.user_name is not None:
        if error := validate_username(user.user_name):
            validation_errors.append({"field": "user_name", "message": error})

    if user.email is not None and not re.match(EMAIL_PATTERN, user.email):
        validation_errors.append({"field": "email", "message": INVALID_EMAIL})

    if user.phone_number is not None:
        if error := validate_phone(user.phone_number):
            validation_errors.append({"field": "phone_number", "message": error})

    return validation_errors


def _validate_user_permissions(user: UpdateUserRequest) -> list:
    """Helper function to validate role and status fields"""
    validation_errors = []

    if user.role is not None and user.role not in ["admin", "user"]:
        validation_errors.append({"field": "role", "message": "invalid role"})

    if user.is_locked is not None and user.is_locked not in [True, False]:
        validation_errors.append({"field": "is_locked", "message": "invalid is_locked"})

    return validation_errors


def validate_update_user(user: UpdateUserRequest) -> Optional[ErrorResponse]:
    validation_errors = []

    # Validate basic fields
    validation_errors.extend(_validate_user_fields(user))

    # Validate permission fields
    validation_errors.extend(_validate_user_permissions(user))

    if validation_errors:
        return error_response(
            message=VALIDATION_FAILED,
            code="USR_023",
            errors=validation_errors,
            details={"context": "validate_update_user"},
        )

    return None


def validate_lock_user(lock_data: LockUserRequest) -> Optional[ErrorResponse]:
    validation_errors = []

    if not lock_data.reason:
        validation_errors.append({"field": "reason", "message": "reason is required"})

    if validation_errors:
        return error_response(
            message=VALIDATION_FAILED,
            code="USR_024",
            errors=validation_errors,
            details={"context": "validate_lock_user"},
        )

    return None


def validate_unlock_user(unlock_data: UnlockUserRequest) -> Optional[ErrorResponse]:
    validation_errors = []

    if not unlock_data.reason:
        validation_errors.append({"field": "reason", "message": "reason is required"})

    if validation_errors:
        return error_response(
            message=VALIDATION_FAILED,
            code="USR_025",
            errors=validation_errors,
            details={"context": "validate_unlock_user"},
        )

    return None
