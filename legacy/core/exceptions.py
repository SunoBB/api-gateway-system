from typing import Any, Optional, Dict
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
    """Safely serialize an object to JSON"""
    try:
        return str(obj)
    except Exception:
        return "Unable to serialize object"


def register_exception_handlers(app: FastAPI):
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        detail_serialized = safe_serialize(exc.detail)
        return error_response(
            message=safe_serialize(exc.detail).strip() or "An error occurred",
            details={"error": detail_serialized},
            response_code=exc.status_code,
            errors=[],
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ):
        """Handle validation exceptions"""
        try:
            errors = exc.errors()
            logger.error(f"Validation error: {errors}")
            return error_response(
                response_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                message="Validation error",
                errors=[
                    {
                        "loc": ["body"],
                        "msg": "An error occurred while processing the request",
                        "type": "validation_error",
                    }
                ],
                details={"context": "validation", "value": safe_serialize(exc)},
            )
        except Exception as e:
            logger.error(f"Error handling validation exception: {str(e)}")
            return error_response(
                message="Validation error",
                response_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                errors=[
                    {
                        "loc": ["body"],
                        "msg": "An error occurred while processing the request",
                        "type": "validation_error",
                    }
                ],
                details={"context": "validation", "value": safe_serialize(exc)},
            )

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError):
        """Handle ValueError exceptions"""
        error_msg = safe_serialize(exc)
        logger.error(f"Value error: {error_msg}")
        return error_response(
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
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle general exceptions"""
        error_msg = safe_serialize(exc)
        logger.error(f"Internal server error: {error_msg}")
        return error_response(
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
        )

    @app.exception_handler(ErrorResponseException)
    async def error_response_exception_handler(request, exc: ErrorResponseException):
        # Nếu là model Pydantic, serialize sang dict qua model_dump_json để xử lý datetime
        if hasattr(exc.error_response, "model_dump_json"):
            content = json.loads(exc.error_response.model_dump_json())
        elif hasattr(exc.error_response, "json"):
            content = json.loads(exc.error_response.json())
        elif hasattr(exc.error_response, "dict"):
            content = exc.error_response.dict()
        else:
            content = exc.error_response
        return JSONResponse(status_code=exc.status_code, content=content)

    # Register the handlers
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(ValueError, value_error_handler)
    app.add_exception_handler(Exception, general_exception_handler)
    app.add_exception_handler(ErrorResponseException, error_response_exception_handler)


class ErrorResponseException(HTTPException):
    def __init__(self, status_code: int, error_response):
        super().__init__(status_code=status_code, detail=error_response)
        self.error_response = error_response


def raise_authentication_failed_error(
    message: str,
    field: str,
    extra: Optional[Dict[str, Any]] = None,
    status_code: int = status.HTTP_401_UNAUTHORIZED,
):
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
