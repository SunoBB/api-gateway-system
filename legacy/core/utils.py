from datetime import datetime, timezone
import os
from typing import Any, Optional
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from typing import Optional
from fastapi import Request
import secrets

from app.core.dto import (
    ErrorResponse,
    PaginatedData,
    PaginatedResponse,
    PaginationInfo,
    SuccessResponse,
)


def get_lmid(request: Request) -> str:
    return getattr(request.state, "lmid", "no-lmid")


def get_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def generate_secret_key() -> str:
    """Generate a cryptographically secure random secret key"""
    return secrets.token_hex(32)


def generate_salt() -> str:
    """Generate a cryptographically secure random salt"""
    return secrets.token_hex(16)


# generate note bank
def get_note_bank(bank_code: int, user_id: str) -> str:
    return f"{datetime.now().strftime('%Y%m%d%H%M%S')}-{bank_code}-{user_id}"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_env_int(key: str, default: int) -> int:
    try:
        value = os.getenv(key, str(default))
        return int(value.split("#")[0].strip())
    except Exception as e:
        print(f"⚠️  Failed to parse {key}, using default {default}. Error: {e}")
        return default


def success_response(
    data: Optional[Any] = None,
    message: str = "Success",
    code: str = "SUCCESS",
    response_code: int = 200,
) -> JSONResponse:
    response = SuccessResponse(
        message=message,
        code=code,
        response_code=response_code,
        data=data,
    )
    return JSONResponse(
        status_code=response_code,
        content=jsonable_encoder(response),
    )


def error_response(
    message: str = "An error occurred",
    code: str = "ERROR",
    response_code: int = 500,
    errors: Optional[list[dict[str, Any]]] = None,
    details: Optional[dict[str, Any]] = None,
) -> JSONResponse:
    response = ErrorResponse(
        message=message,
        code=code,
        response_code=response_code,
        errors=errors or [],
        details=details or {},
    )
    return JSONResponse(
        status_code=response_code,
        content=jsonable_encoder(response),
    )


def paginated_response(
    message: str = "Success",
    code: str = "SUCCESS",
    response_code: int = 200,
    page: Optional[int] = None,
    page_size: Optional[int] = None,
    total_items: Optional[int] = None,
    items: Optional[list[Any]] = None,
) -> JSONResponse:
    response = PaginatedResponse(
        message=message,
        code=code,
        response_code=response_code,
        data=PaginatedData[Any](
            items=items or [],
            pagination=PaginationInfo(
                current_page=page,
                page_size=page_size,
                total_pages=(total_items // page_size) + 1 if page_size else 1,
                total_items=total_items or 0,
                has_next=(page < (total_items // page_size)) if page_size else False,
                has_previous=(page > 1) if page_size else False,
            ),
        ),
    )
    return JSONResponse(
        status_code=response_code,
        content=jsonable_encoder(response),
    )
