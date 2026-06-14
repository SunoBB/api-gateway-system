from typing import Union
from fastapi import Request
from app.core.dto import ErrorResponse, SuccessResponse
from app.modules.scholarships.repositories import ScholarshipRepository
from app.modules.scholarships.schemas import (
    ScholarshipCreate, 
    ScholarshipUpdate, 
    ScholarshipResponse,
    ScholarshipWithStats,
    ScholarshipFilter
)
from app.modules.scholarships.country_inference import infer_country
from app.core.utils import success_response, error_response
from app.modules.scholarships.validators import (
    validate_scholarship_create,
    validate_scholarship_update
)
from uuid import UUID
from fastapi import status
from loguru import logger
from app.core.activity_logger import log_activity


class ScholarshipService:
    def __init__(self, repository: ScholarshipRepository, request: Request):
        self.repository = repository
        self.request = request

    async def create_scholarship(
        self, scholarship_data: ScholarshipCreate, user_id: UUID
    ) -> Union[SuccessResponse[ScholarshipResponse], ErrorResponse]:
        """Create a new scholarship"""
        logger.debug(f"Creating scholarship: {scholarship_data.title}")
        
        try:
            # Validate input data
            validation_errors = validate_scholarship_create(scholarship_data)
            if validation_errors:
                return validation_errors

            # Auto-infer country if not provided or blank
            if not scholarship_data.country or not str(scholarship_data.country).strip():
                guess = infer_country(
                    title=scholarship_data.title,
                    location=scholarship_data.location,
                    description=scholarship_data.description,
                    application_url=scholarship_data.application_url,
                )
                if guess:
                    country_name, iso_code, source = guess
                    logger.debug(f"Auto-detected country '{country_name}' ({iso_code}) from {source}")
                    # Prefer storing the canonical country name
                    scholarship_data = scholarship_data.model_copy(update={"country": country_name})

            # Create scholarship
            scholarship = await self.repository.create_scholarship(scholarship_data, user_id)
            if not scholarship:
                return error_response(
                    message="Failed to create scholarship",
                    code="SCHOLARSHIP_001",
                    response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    errors=[{"field": "system", "message": "Database error"}]
                )

            response = ScholarshipResponse(**scholarship)
            return success_response(
                message="Scholarship created successfully",
                code="SCHOLARSHIP_002",
                response_code=status.HTTP_201_CREATED,
                data=response.model_dump()
            )

        except Exception as e:
            logger.error(f"Error creating scholarship: {e}")
            return error_response(
                message="Failed to create scholarship",
                code="SCHOLARSHIP_003",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": "Internal server error"}]
            )

    async def get_scholarship(
        self, scholarship_id: UUID
    ) -> Union[SuccessResponse[ScholarshipWithStats], ErrorResponse]:
        """Get scholarship by ID"""
        logger.debug(f"Getting scholarship: {scholarship_id}")
        
        try:
            scholarship = await self.repository.get_scholarship_by_id(scholarship_id)
            if not scholarship:
                return error_response(
                    message="Scholarship not found",
                    code="SCHOLARSHIP_004",
                    response_code=status.HTTP_404_NOT_FOUND,
                    errors=[{"field": "id", "message": "Scholarship not found"}]
                )

            response = ScholarshipWithStats(**scholarship)
            return success_response(
                message="Scholarship retrieved successfully",
                code="SCHOLARSHIP_005",
                response_code=status.HTTP_200_OK,
                data=response.model_dump()
            )

        except Exception as e:
            logger.error(f"Error getting scholarship: {e}")
            return error_response(
                message="Failed to get scholarship",
                code="SCHOLARSHIP_006",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": "Internal server error"}]
            )

    async def list_my_scholarships(
        self, 
        user_id: UUID,
        *,
        filter_status: str | None = None,
        q: str | None = None,
        page: int = 1,
        size: int = 10,
        order: str = "DESC"
    ) -> Union[SuccessResponse[dict], ErrorResponse]:
        """List scholarships created by a specific user with pagination and filters"""
        try:
            scholarships, total = await self.repository.get_my_scholarships(
                user_id=user_id,
                filter_status=filter_status,
                q=q,
                page=page,
                size=size,
                order=order
            )
            total_pages = (total + size - 1) // size

            return success_response(
                message="My scholarships retrieved successfully",
                code="SCHOLARSHIP_020",
                response_code=status.HTTP_200_OK,
                data={
                    "scholarships": scholarships,
                    "pagination": {
                        "current_page": page,
                        "total_pages": total_pages,
                        "total_count": total,
                        "limit": size,
                        "has_next": page < total_pages,
                        "has_prev": page > 1
                    }
                }
            )
            
        except Exception as e:
            logger.error(f"Error listing my scholarships: {e}")
            return error_response(
                message="Failed to list my scholarships",
                code="SCHOLARSHIP_021",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": str(e)}]
            )


    async def get_my_scholarship_by_id(
        self, 
        user_id: UUID, 
        scholarship_id: UUID
    ) -> Union[SuccessResponse[dict], ErrorResponse]:
        """Get detail of a specific scholarship created by user"""
        try:
            scholarship = await self.repository.get_my_scholarships(
                user_id=user_id,
                scholarship_id=scholarship_id
            )
            if not scholarship:
                return error_response(
                    message="Scholarship not found",
                    code="SCHOLARSHIP_022",
                    response_code=status.HTTP_404_NOT_FOUND,
                    errors=[{"field": "id", "message": "Scholarship not found or no permission"}]
                )

            return success_response(
                message="Scholarship retrieved successfully",
                code="SCHOLARSHIP_023",
                response_code=status.HTTP_200_OK,
                data=scholarship
            )
            
        except Exception as e:
            logger.error(f"Error getting scholarship detail: {e}")
            return error_response(
                message="Failed to get scholarship detail",
                code="SCHOLARSHIP_024",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": str(e)}]
            )
    async def get_scholarships(
        self, 
        filters: ScholarshipFilter = None,
        page: int = 1,
        limit: int = 10
    ) -> Union[SuccessResponse[dict], ErrorResponse]:
        """Get scholarships with pagination and filters"""
        logger.debug(f"Getting scholarships - page: {page}, limit: {limit}")
        
        try:
            # Validate pagination
            if page < 1:
                page = 1
            if limit < 1 or limit > 100:
                limit = 10

            scholarships = await self.repository.get_scholarships(filters, page, limit)
            total_count = await self.repository.get_scholarship_count(filters)
            
            total_pages = (total_count + limit - 1) // limit

            response_data = {
                "scholarships": [ScholarshipWithStats(**s).model_dump() for s in scholarships],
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
                message="Scholarships retrieved successfully",
                code="SCHOLARSHIP_007",
                response_code=status.HTTP_200_OK,
                data=response_data
            )

        except Exception as e:
            logger.error(f"Error getting scholarships: {e}")
            return error_response(
                message="Failed to get scholarships",
                code="SCHOLARSHIP_008",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": "Internal server error"}]
            )

    async def update_scholarship(
        self, scholarship_id: UUID, update_data: ScholarshipUpdate
    ) -> Union[SuccessResponse[ScholarshipResponse], ErrorResponse]:
        """Update scholarship"""
        logger.debug(f"Updating scholarship: {scholarship_id}")
        
        try:
            # Validate input data
            validation_errors = validate_scholarship_update(update_data)
            if validation_errors:
                return validation_errors

            # Check if scholarship exists
            existing = await self.repository.get_scholarship_by_id(scholarship_id)
            if not existing:
                return error_response(
                    message="Scholarship not found",
                    code="SCHOLARSHIP_009",
                    response_code=status.HTTP_404_NOT_FOUND,
                    errors=[{"field": "id", "message": "Scholarship not found"}]
                )

            # Update scholarship
            update_dict = update_data.model_dump(exclude_unset=True)
            updated_scholarship = await self.repository.update_scholarship(
                scholarship_id, update_dict
            )

            if not updated_scholarship:
                return error_response(
                    message="Failed to update scholarship",
                    code="SCHOLARSHIP_010",
                    response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    errors=[{"field": "system", "message": "Database error"}]
                )

            response = ScholarshipResponse(**updated_scholarship)
            return success_response(
                message="Scholarship updated successfully",
                code="SCHOLARSHIP_011",
                response_code=status.HTTP_200_OK,
                data=response.model_dump()
            )

        except Exception as e:
            logger.error(f"Error updating scholarship: {e}")
            return error_response(
                message="Failed to update scholarship",
                code="SCHOLARSHIP_012",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": "Internal server error"}]
            )

    async def delete_scholarship(
        self, scholarship_id: UUID
    ) -> Union[SuccessResponse[None], ErrorResponse]:
        """Delete scholarship (soft delete)"""
        logger.debug(f"Deleting scholarship: {scholarship_id}")
        
        try:
            # Check if scholarship exists
            existing = await self.repository.get_scholarship_by_id(scholarship_id)
            if not existing:
                return error_response(
                    message="Scholarship not found",
                    code="SCHOLARSHIP_013",
                    response_code=status.HTTP_404_NOT_FOUND,
                    errors=[{"field": "id", "message": "Scholarship not found"}]
                )

            # Delete scholarship
            success = await self.repository.delete_scholarship(scholarship_id)
            if not success:
                return error_response(
                    message="Failed to delete scholarship",
                    code="SCHOLARSHIP_014",
                    response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    errors=[{"field": "system", "message": "Database error"}]
                )

            return success_response(
                message="Scholarship deleted successfully",
                code="SCHOLARSHIP_015",
                response_code=status.HTTP_200_OK,
                data=None
            )

        except Exception as e:
            logger.error(f"Error deleting scholarship: {e}")
            return error_response(
                message="Failed to delete scholarship",
                code="SCHOLARSHIP_016",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": "Internal server error"}]
            )

    async def get_expiring_scholarships(
        self, days: int = 7
    ) -> Union[SuccessResponse[list], ErrorResponse]:
        """Get scholarships expiring within specified days"""
        logger.debug(f"Getting scholarships expiring in {days} days")
        
        try:
            scholarships = await self.repository.get_expiring_scholarships(days)
            response_data = [ScholarshipResponse(**s).model_dump() for s in scholarships]

            return success_response(
                message=f"Expiring scholarships retrieved successfully",
                code="SCHOLARSHIP_017",
                response_code=status.HTTP_200_OK,
                data=response_data
            )

        except Exception as e:
            logger.error(f"Error getting expiring scholarships: {e}")
            return error_response(
                message="Failed to get expiring scholarships",
                code="SCHOLARSHIP_018",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": "Internal server error"}]
            )

    async def log_viewed_scholarships(self, user_id: UUID, count: int, note: str | None = None) -> None:
        """Record an activity when a user views N scholarships (e.g., new ones)."""
        try:
            await log_activity(
                self.repository.pool,
                str(user_id),
                "SCHOLARSHIPS_VIEWED",
                {
                    "count": int(count),
                    **({"note": note} if note else {}),
                },
            )
        except Exception:
            # Do not propagate logging errors
            pass
