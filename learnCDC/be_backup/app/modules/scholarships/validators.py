from app.core.dto import ErrorResponse
from app.core.utils import error_response
from app.modules.scholarships.schemas import ScholarshipCreate, ScholarshipUpdate
from fastapi import status
from datetime import datetime
from app.core.timezone import today_tz
from urllib.parse import urlparse


def is_valid_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        return all([parsed.scheme, parsed.netloc])
    except Exception:
        return False


def _today_vn_date():
    return today_tz()


def validate_scholarship_create(data: ScholarshipCreate) -> ErrorResponse | None:
    errors = []

    # Tiêu đề
    if not data.title or len(data.title.strip()) < 5:
        errors.append({"field": "title", "message": "Tiêu đề phải có ít nhất 5 ký tự."})

    # Deadline
    if not data.deadline:
        errors.append({"field": "deadline", "message": "Hạn nộp là bắt buộc."})
    elif data.deadline.date() < _today_vn_date():
        errors.append({"field": "deadline", "message": "Hạn nộp phải ở tương lai (theo giờ VN)."})

    # # Số tiền
    # if data.amount is not None and data.amount < 0:
    #     errors.append({"field": "amount", "message": "Giá trị học bổng không được âm."})

    # Đường dẫn (nếu có)
    if data.application_url and not is_valid_url(data.application_url):
        errors.append({"field": "application_url", "message": "Đường dẫn không hợp lệ."})

    # Điều kiện (optional)
    if data.requirements and len(data.requirements.strip()) < 10:
        errors.append({"field": "requirements", "message": "Điều kiện không đủ rõ ràng."})

    if errors:
        return error_response(
            message="Dữ liệu không hợp lệ",
            code="SCHOLARSHIP_VALIDATION_001",
            response_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            errors=errors
        )

    return None


def validate_scholarship_update(data: ScholarshipUpdate) -> ErrorResponse | None:
    errors = []

    if data.title is not None and len(data.title.strip()) < 5:
        errors.append({"field": "title", "message": "Tiêu đề phải có ít nhất 5 ký tự."})

    # if data.amount is not None and data.amount < 0:
    #     errors.append({"field": "amount", "message": "Giá trị học bổng không hợp lệ."})

    if data.deadline is not None and data.deadline.date() < _today_vn_date():
        errors.append({"field": "deadline", "message": "Hạn nộp phải ở tương lai (theo giờ VN)."})

    if data.application_url and not is_valid_url(data.application_url):
        errors.append({"field": "application_url", "message": "Đường dẫn không hợp lệ."})

    if data.requirements and len(data.requirements.strip()) < 10:
        errors.append({"field": "requirements", "message": "Điều kiện không đủ rõ ràng."})

    if errors:
        return error_response(
            message="Dữ liệu cập nhật không hợp lệ",
            code="SCHOLARSHIP_VALIDATION_002",
            response_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            errors=errors
        )

    return None
