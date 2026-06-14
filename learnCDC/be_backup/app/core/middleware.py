from uuid import uuid4
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
import time
import json

from app.core.dto import ErrorResponse
from loguru import logger

from app.core.utils import get_ip

SENSITIVE_FIELDS = {
    "password",
    "token",
    "access_token",
    "refresh_token",
    "otp",
    "qr_code_data",
    "password_confirm",
    "secret_key",
}


def mask_sensitive(
    data,  # du lieu can mask
):
    """
    Mask cac truong nhay cam trong dict/list.

    Tra ve:
        Any: Du lieu da duoc mask.
    """
    if isinstance(data, dict):
        return {
            key: ("***" if key in SENSITIVE_FIELDS else mask_sensitive(value))
            for key, value in data.items()
        }
    elif isinstance(data, list):
        return [mask_sensitive(item) for item in data]
    return data


# -----------------------
# Middleware: Logging
# -----------------------


class LogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        """
        Ghi log request/response va mask thong tin nhay cam.

        Tra ve:
            Response: Response da duoc rebuild.
        """
        start_time = time.time()
        lmid = uuid4().hex[:8]
        request.state.lmid = lmid
        ip = get_ip(request)
        # read body request
        request_body = await request.body()
        try:
            request_data = request_body.decode("utf-8")
            request_json = json.loads(request_data) if request_data else {}
            masked_request = mask_sensitive(request_json)
        except Exception:
            masked_request = request_body.decode("utf-8", errors="ignore")

        logger.info(f"[LMID:{lmid}]: {request.method} {request.url.path} ip: {ip}")
        logger.debug(f"[LMID:{lmid}]: Headers: {dict(request.headers)}")
        logger.debug(
            f"[LMID:{lmid}]: Request Body:\n{json.dumps(masked_request, indent=2)}"
        )
        # call API
        response: Response = await call_next(request)

        # read response body
        response_body = b""
        async for chunk in response.body_iterator:
            response_body += chunk

        # Rebuild response
        new_response = Response(
            content=response_body,
            status_code=response.status_code,
            headers=dict(response.headers),
            media_type=response.media_type,
        )

        try:
            response_text = response_body.decode("utf-8")
            response_json = json.loads(response_text)
            masked_response = mask_sensitive(response_json)
        except Exception:
            masked_response = response_body.decode("utf-8", errors="ignore")

        duration = time.time() - start_time
        logger.debug(
            f"[LMID:{lmid}]: Response:\n"
            f"Status: {response.status_code} "
            f"Time: {duration:.2f} "
            f"Body: {json.dumps(masked_response, indent=2) if isinstance(masked_response, dict) else masked_response}"
        )

        return new_response
