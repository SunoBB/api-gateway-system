from app.core.dto import ErrorResponse
from app.core.utils import error_response
from fastapi import status
from typing import Union, Optional


def validate_role_create(role_data) -> Optional[ErrorResponse]:
    """Validate role creation data"""
    errors = []
    
    if not role_data.name or len(role_data.name.strip()) == 0:
        errors.append({"field": "name", "message": "Role name is required"})
    
    if role_data.name and len(role_data.name) > 50:
        errors.append({"field": "name", "message": "Role name must be less than 50 characters"})
    
    # Check for valid role name characters
    if role_data.name and not role_data.name.replace('_', '').replace('-', '').isalnum():
        errors.append({"field": "name", "message": "Role name can only contain letters, numbers, underscores, and hyphens"})
    
    if errors:
        return error_response(
            message="Validation failed",
            code="ROLE_VALIDATION_001",
            response_code=status.HTTP_400_BAD_REQUEST,
            errors=errors
        )
    
    return None


def validate_role_update(role_data) -> Optional[ErrorResponse]:
    """Validate role update data"""
    errors = []
    
    if hasattr(role_data, 'name') and role_data.name is not None:
        if len(role_data.name.strip()) == 0:
            errors.append({"field": "name", "message": "Role name cannot be empty"})
        elif len(role_data.name) > 50:
            errors.append({"field": "name", "message": "Role name must be less than 50 characters"})
        elif not role_data.name.replace('_', '').replace('-', '').isalnum():
            errors.append({"field": "name", "message": "Role name can only contain letters, numbers, underscores, and hyphens"})
    
    if errors:
        return error_response(
            message="Validation failed",
            code="ROLE_VALIDATION_002",
            response_code=status.HTTP_400_BAD_REQUEST,
            errors=errors
        )
    
    return None