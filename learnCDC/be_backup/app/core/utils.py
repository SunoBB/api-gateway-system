from datetime import datetime, timezone
import os
from typing import Any, Optional, TypeVar, Union, overload, Literal
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from fastapi import Request
import secrets

from app.core.dto import (
    ErrorResponse,
    PaginatedData,
    PaginatedResponse,
    PaginationInfo,
    SuccessResponse,
)
from app.core.timezone import iso_now_tz, strftime_now_tz


def get_lmid(request: Request) -> str:
    """
    Lay LMID tu request state.

    Tra ve:
        str: Gia tri LMID hoac mac dinh.
    """
    return getattr(request.state, "lmid", "no-lmid")


def get_ip(request: Request) -> str:
    """
    Lay dia chi IP tu request.

    Tra ve:
        str: Dia chi IP hoac "unknown".
    """
    return request.client.host if request.client else "unknown"


def generate_secret_key() -> str:
    """
    Tao secret key ngau nhien voi do an toan cao.

    Tra ve:
        str: Chuoi secret key.
    """
    return secrets.token_hex(32)


def generate_salt() -> str:
    """
    Tao salt ngau nhien voi do an toan cao.

    Tra ve:
        str: Chuoi salt.
    """
    return secrets.token_hex(16)


# generate note bank
def get_note_bank(bank_code: int, user_id: str) -> str:
    """
    Tao chuoi ghi chu giao dich theo thoi gian, ma bank va user.

    Tra ve:
        str: Chuoi note bank.
    """
    return f"{strftime_now_tz('%Y%m%d%H%M%S')}-{bank_code}-{user_id}"


def utc_now() -> str:
    """
    Lay thoi gian hien tai theo UTC.

    Tra ve:
        str: ISO timestamp UTC.
    """
    return datetime.now(timezone.utc).isoformat()


def local_now() -> str:
    """
    Lay thoi gian hien tai theo timezone cau hinh.

    Tra ve:
        str: ISO timestamp theo APP_TZ.
    """
    return iso_now_tz()


def get_env_int(key: str, default: int) -> int:
    """
    Doc bien moi truong dang so nguyen, co fallback.

    Tra ve:
        int: Gia tri doc duoc hoac default.
    """
    try:
        value = os.getenv(key, str(default))
        return int(value.split("#")[0].strip())
    except Exception as e:
        print(f"⚠️  Failed to parse {key}, using default {default}. Error: {e}")
        return default


T = TypeVar("T")


@overload
def success_response(
    data: Optional[T] = ...,
    message: str = ...,
    code: str = ...,
    response_code: int = ...,
    *,
    as_json: Literal[True],
) -> JSONResponse:
    ...


@overload
def success_response(
    data: Optional[T] = ...,
    message: str = ...,
    code: str = ...,
    response_code: int = ...,
    *,
    as_json: Literal[False] = ...,
) -> SuccessResponse[T]:
    ...


def success_response(
    data: T | None = None,
    message: str = "Success",
    code: str = "SUCCESS",
    response_code: int = 200,
    *,
    as_json: bool = False,
) -> Union[SuccessResponse[T], JSONResponse]:
    """
    Tao response thanh cong theo kieu model hoac JSONResponse.

    Tra ve:
        SuccessResponse | JSONResponse: Response thanh cong.
    """
    response = SuccessResponse[T](
        message=message,
        code=code,
        response_code=response_code,
        data=data,
    )
    if not as_json:
        return response

    return JSONResponse(
        status_code=response_code,
        content=jsonable_encoder(response),
    )


@overload
def error_response(
    message: str = ...,
    code: Optional[str] = ...,
    response_code: int = ...,
    errors: Optional[list[dict[str, Any]]] = ...,
    details: Optional[dict[str, Any]] = ...,
    *,
    as_json: Literal[True],
) -> JSONResponse:
    ...


@overload
def error_response(
    message: str = ...,
    code: Optional[str] = ...,
    response_code: int = ...,
    errors: Optional[list[dict[str, Any]]] = ...,
    details: Optional[dict[str, Any]] = ...,
    *,
    as_json: Literal[False] = ...,
) -> ErrorResponse:
    ...


def error_response(
    message: str = "An error occurred",
    code: Optional[str] = None,
    response_code: int = 500,
    errors: Optional[list[dict[str, Any]]] = None,
    details: Optional[dict[str, Any]] = None,
    *,
    as_json: bool = False,
) -> Union[ErrorResponse, JSONResponse]:
    """
    Tao response loi theo kieu model hoac JSONResponse.

    Tra ve:
        ErrorResponse | JSONResponse: Response loi.
    """
    # Map common HTTP status codes to descriptive error codes
    status_code_map = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        409: "CONFLICT",
        422: "VALIDATION_ERROR",
        429: "TOO_MANY_REQUESTS",
        500: "INTERNAL_SERVER_ERROR",
        502: "BAD_GATEWAY",
        503: "SERVICE_UNAVAILABLE",
        504: "GATEWAY_TIMEOUT",
    }

    # If code is missing or was left as a generic placeholder, infer from response_code
    inferred_code = status_code_map.get(response_code, "UNKNOWN_ERROR")
    final_code = (code or "").strip() or inferred_code
    if final_code.upper() == "ERROR":
        final_code = inferred_code

    response = ErrorResponse(
        message=message,
        code=final_code,
        response_code=response_code,
        errors=errors or [],
        details=details or {},
    )
    if not as_json:
        return response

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
    """
    Tao response phan trang theo cau truc chuan.

    Tra ve:
        JSONResponse: Response phan trang.
    """
    current_page = page if page and page > 0 else 1
    page_size_value = page_size if page_size and page_size > 0 else 0
    total_items_value = total_items if total_items is not None else len(items or [])
    if page_size_value == 0:
        page_size_value = max(len(items or []), 1)

    total_pages_value = (
        (total_items_value + page_size_value - 1) // page_size_value
        if page_size_value
        else 1
    )
    has_next = current_page < total_pages_value
    has_previous = current_page > 1

    response = PaginatedResponse(
        message=message,
        code=code,
        response_code=response_code,
        data=PaginatedData[Any](
            items=items or [],
            pagination=PaginationInfo(
                current_page=current_page,
                page_size=page_size_value,
                total_pages=total_pages_value,
                total_items=total_items_value,
                has_next=has_next,
                has_previous=has_previous,
            ),
        ),
    )
    return JSONResponse(
        status_code=response_code,
        content=jsonable_encoder(response),
    )
