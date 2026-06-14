from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
import time
from app.core import setup_logger
from app.utils import extract_client_info

logger = setup_logger(__name__)

class LoggingMiddleware(BaseHTTPMiddleware):
    """Request/Response logging middleware"""
    
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        client_info = extract_client_info(request)
        
        logger.info(
            f"→ {client_info['method']} {client_info['path']} "
            f"from {client_info['ip']}"
        )
        
        response = await call_next(request)
        
        duration = time.time() - start_time
        
        logger.info(
            f"← {client_info['method']} {client_info['path']} "
            f"[{response.status_code}] {duration:.3f}s"
        )
        
        response.headers["X-Process-Time"] = f"{duration:.3f}"
        response.headers["X-Gateway-Version"] = settings.VERSION
        
        return response
