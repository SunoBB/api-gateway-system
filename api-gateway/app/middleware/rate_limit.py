from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
import time
from typing import Dict
from app.core import settings, setup_logger

logger = setup_logger(__name__)

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware"""
    
    def __init__(self, app):
        super().__init__(app)
        self.requests: Dict[str, list] = {}
        self.enabled = settings.RATE_LIMIT_ENABLED
        self.max_requests = settings.RATE_LIMIT_REQUESTS
        self.window = settings.RATE_LIMIT_WINDOW
    
    async def dispatch(self, request: Request, call_next):
        if not self.enabled or request.url.path in ["/health", "/"]:
            return await call_next(request)
        
        client_id = self._get_client_id(request)
        current_time = time.time()
        
        self._cleanup_old_entries(current_time)
        
        if not self._check_rate_limit(client_id, current_time):
            logger.warning(f"Rate limit exceeded for {client_id}")
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded"},
                headers={"Retry-After": str(self.window)}
            )
        
        response = await call_next(request)
        
        remaining = self._get_remaining(client_id, current_time)
        response.headers["X-RateLimit-Limit"] = str(self.max_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        
        return response
    
    def _get_client_id(self, request: Request) -> str:
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return f"ip:{forwarded_for.split(',')[0]}"
        return f"ip:{request.client.host if request.client else 'unknown'}"
    
    def _check_rate_limit(self, client_id: str, current_time: float) -> bool:
        if client_id not in self.requests:
            self.requests[client_id] = []
        
        self.requests[client_id].append(current_time)
        
        window_start = current_time - self.window
        recent_requests = [
            t for t in self.requests[client_id] if t > window_start
        ]
        self.requests[client_id] = recent_requests
        
        return len(recent_requests) <= self.max_requests
    
    def _get_remaining(self, client_id: str, current_time: float) -> int:
        if client_id not in self.requests:
            return self.max_requests
        
        window_start = current_time - self.window
        recent_count = len([
            t for t in self.requests[client_id] if t > window_start
        ])
        
        return max(0, self.max_requests - recent_count)
    
    def _cleanup_old_entries(self, current_time: float):
        cleanup_threshold = current_time - self.window - 60
        
        for client_id in list(self.requests.keys()):
            self.requests[client_id] = [
                t for t in self.requests[client_id]
                if t > cleanup_threshold
            ]
            
            if not self.requests[client_id]:
                del self.requests[client_id]
