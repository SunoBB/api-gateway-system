from typing import Any, Optional, Dict, cast
from fastapi import HTTPException, Request, FastAPI, status
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.core.dto import ErrorResponse
from loguru import logger
from fastapi.responses import JSONResponse
from pydantic import ValidationError
import json

from app.core.utils import error_response


def safe_serialize(obj):
    """
    Serialize an toan, tranh loi khi chuyen sang chuoi.

    Tra ve:
        str: Chuoi dai dien cua doi tuong.
    """
    try:
        return str(obj)
    except Exception:
        return "Unable to serialize object"


def register_exception_handlers(app: FastAPI):
    """
    Dang ky cac exception handler cho FastAPI app.

    Tra ve:
        None
    """
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """
        Xu ly cac HTTPException tu Starlette.

        Tra ve:
            JSONResponse: Response loi da duoc chuan hoa.
        """
        http_exc = cast(StarletteHTTPException, exc)
        detail_serialized = safe_serialize(http_exc.detail)
        status_code_map = {
            400: "BAD_REQUEST",
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            409: "CONFLICT",
            422: "VALIDATION_ERROR",
            429: "TOO_MANY_REQUESTS",
            500: "INTERNAL_SERVER_ERROR",
            503: "SERVICE_UNAVAILABLE",
        }
        return cast(
            JSONResponse,
            error_response(
                message=safe_serialize(http_exc.detail).strip() or "An error occurred",
                code=status_code_map.get(http_exc.status_code, "UNKNOWN_ERROR"),
                details={"error": detail_serialized},
                response_code=http_exc.status_code,
                errors=[],
                as_json=True,
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """
        Xu ly loi validation cua FastAPI/Pydantic.

        Tra ve:
            JSONResponse: Response loi validation.
        """
        validation_exc = cast(RequestValidationError, exc)
        try:
            errors = validation_exc.errors()
            logger.error(f"Validation error: {errors}")
            return cast(
                JSONResponse,
                error_response(
                    response_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    message="Validation error",
                    code="VALIDATION_ERROR",
                    errors=[
                        {
                            "loc": ["body"],
                            "msg": "An error occurred while processing the request",
                            "type": "validation_error",
                        }
                    ],
                    details={"context": "validation", "value": safe_serialize(validation_exc)},
                    as_json=True,
                ),
            )
        except Exception as e:
            logger.error(f"Error handling validation exception: {str(e)}")
            return cast(
                JSONResponse,
                error_response(
                    message="Validation error",
                    code="VALIDATION_ERROR",
                    response_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    errors=[
                        {
                            "loc": ["body"],
                            "msg": "An error occurred while processing the request",
                            "type": "validation_error",
                        }
                    ],
                    details={"context": "validation", "value": safe_serialize(validation_exc)},
                    as_json=True,
                ),
            )

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: Exception) -> JSONResponse:
        """
        Xu ly loi ValueError.

        Tra ve:
            JSONResponse: Response loi cho ValueError.
        """
        value_error = cast(ValueError, exc)
        error_msg = safe_serialize(value_error)
        logger.error(f"Value error: {error_msg}")
        return cast(
            JSONResponse,
            error_response(
                message="Invalid value",
                code="VALUE_ERROR",
                response_code=status.HTTP_400_BAD_REQUEST,
                errors=[
                    {
                        "loc": ["body"],
                        "msg": error_msg,
                        "type": "value_error",
                    }
                ],
                details={"context": "value_error", "value": error_msg},
                as_json=True,
            ),
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        """
        Xu ly cac loi chung.

        Tra ve:
            JSONResponse: Response loi tong quat.
        """
        error_msg = safe_serialize(exc)
        logger.error(f"Internal server error: {error_msg}")
        return cast(
            JSONResponse,
            error_response(
                message=error_msg.strip() or "An error occurred",
                code="INTERNAL_SERVER_ERROR",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[
                    {
                        "loc": ["body"],
                        "msg": error_msg,
                        "type": "internal_server_error",
                    }
                ],
                details={"context": "general_exception", "value": error_msg},
                as_json=True,
            ),
        )

    @app.exception_handler(ErrorResponseException)
    async def error_response_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """
        Xu ly ErrorResponseException va chuyen ve JSONResponse.

        Tra ve:
            JSONResponse: Response loi da duoc serialize.
        """
        error_exc = cast(ErrorResponseException, exc)
        # Nếu là model Pydantic, serialize sang dict qua model_dump_json để xử lý datetime
        if hasattr(error_exc.error_response, "model_dump_json"):
            content = json.loads(error_exc.error_response.model_dump_json())
        elif hasattr(error_exc.error_response, "json"):
            content = json.loads(error_exc.error_response.json())
        elif hasattr(error_exc.error_response, "dict"):
            content = error_exc.error_response.dict()
        else:
            content = error_exc.error_response
        return JSONResponse(status_code=error_exc.status_code, content=content)

    # Register the handlers
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(ValueError, value_error_handler)
    app.add_exception_handler(Exception, general_exception_handler)
    app.add_exception_handler(ErrorResponseException, error_response_exception_handler)


class ErrorResponseException(HTTPException):
    def __init__(self, status_code: int, error_response):
        """
        Khoi tao exception voi error_response tu dinh nghia.

        Tra ve:
            None
        """
        super().__init__(status_code=status_code, detail=error_response)
        self.error_response = error_response


def raise_authentication_failed_error(
    message: str,
    field: str,
    extra: Optional[Dict[str, Any]] = None,
    status_code: int = status.HTTP_401_UNAUTHORIZED,
):
    """
    Nem loi xac thuc that bai voi payload chuan.

    Tra ve:
        None
    """
    raise ErrorResponseException(
        status_code=status_code,
        error_response={
            "success": False,
            "response_code": status_code,
            "message": message,
            "code": "AUTH_004",
            "errors": [
                {
                    "field": field,
                    "message": message,
                }
            ],
        },
    )
