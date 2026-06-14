from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, TypeVar, Generic, List
from datetime import datetime
from app.core.timezone import now_tz

T = TypeVar("T")

SUCCESS_DESCRIPTION = "Indicates if the request was successful"
RESPONSE_CODE_DESCRIPTION = "Response code"


class BaseResponse(BaseModel):
    """Base response model with common fields"""

    success: bool = Field(default=True, description=SUCCESS_DESCRIPTION)
    timestamp: datetime = Field(
        default_factory=lambda: now_tz(), description="Response timestamp (APP_TZ)"
    )
    message: str = Field(..., description="Response message")
    code: str = Field(..., description="Response code for error handling")
    response_code: int = Field(default=200, description=RESPONSE_CODE_DESCRIPTION)


class SuccessResponse(BaseResponse, Generic[T]):
    """Success response model with data"""

    success: bool = Field(default=True, description=SUCCESS_DESCRIPTION)
    response_code: int = Field(default=200, description=RESPONSE_CODE_DESCRIPTION)
    data: Optional[T] = Field(None, description="Response data")


class ErrorResponse(BaseResponse):
    """Error response model"""

    success: bool = Field(default=False, description=SUCCESS_DESCRIPTION)
    response_code: int = Field(default=500, description=RESPONSE_CODE_DESCRIPTION)
    errors: List[Dict[str, Any]] = Field(
        default_factory=list, description="List of errors"
    )
    details: Dict[str, Any] = Field(
        default_factory=dict, description="Additional error details"
    )


class PaginationInfo(BaseModel):
    """Pagination information"""

    current_page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Number of items per page")
    total_pages: int = Field(..., description="Total number of pages")
    total_items: int = Field(..., description="Total number of items")
    has_next: bool = Field(..., description="Whether there is a next page")
    has_previous: bool = Field(..., description="Whether there is a previous page")


class PaginatedData(BaseModel, Generic[T]):
    """Paginated data model"""

    items: List[T] = Field(..., description="List of items")
    pagination: PaginationInfo = Field(..., description="Pagination information")


class PaginatedResponse(SuccessResponse[PaginatedData[T]]):
    """Paginated response model"""

    data: Optional[PaginatedData[T]] = Field(None, description="Paginated data")
