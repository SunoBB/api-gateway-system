#!/bin/bash
echo "🚀 Creating Production-Ready API Gateway"
mkdir -p api-gateway
cd api-gateway

####################################
# Project Structure
####################################
mkdir -p app/{core,deps,services,middleware,routes,utils}

####################################
# Core - Configuration
####################################
cat > app/core/config.py <<'EOF'
from pydantic_settings import BaseSettings
from typing import Dict, List

class Settings(BaseSettings):
    # App Info
    APP_NAME: str = "API Gateway"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # CORS
    CORS_ORIGINS: List[str] = ["*"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = ["*"]
    CORS_ALLOW_HEADERS: List[str] = ["*"]
    
    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60  # seconds
    
    # Proxy Settings
    PROXY_TIMEOUT: int = 30
    PROXY_MAX_RETRIES: int = 3
    PROXY_RETRY_DELAY: float = 0.5  # seconds
    
    # Health Check
    HEALTH_CHECK_TIMEOUT: int = 5
    HEALTH_CHECK_INTERVAL: int = 30
    
    # Service Registry
    SERVICES: Dict[str, str] = {
        "auth": "http://localhost:8001/api/auth/v1",
        "users": "http://localhost:8001/api/users/v1",
        "products": "http://localhost:8001/api/products/v1",
        "orders": "http://localhost:8001/api/orders/v1",
    }
    
    # Environment variable overrides
    SERVICE_AUTH_URL: str | None = None
    SERVICE_USERS_URL: str | None = None
    SERVICE_PRODUCTS_URL: str | None = None
    SERVICE_ORDERS_URL: str | None = None
    
    # Public routes (no auth required)
    PUBLIC_ROUTES: List[str] = [
        "/api/auth/",
        "/health",
        "/",
        "/docs",
        "/openapi.json",
    ]
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    def get_service_url(self, service_name: str) -> str | None:
        """Get service URL with environment variable override"""
        env_var = f"service_{service_name}_url"
        env_value = getattr(self, env_var, None)
        
        if env_value:
            return env_value
        
        return self.SERVICES.get(service_name)

settings = Settings()
EOF

####################################
# Core - Logger
####################################
cat > app/core/logger.py <<'EOF'
import logging
import sys
from .config import settings

class ColoredFormatter(logging.Formatter):
    """Custom formatter with colors"""
    
    COLORS = {
        'DEBUG': '\033[94m',
        'INFO': '\033[92m',
        'WARNING': '\033[93m',
        'ERROR': '\033[91m',
        'CRITICAL': '\033[95m',
        'RESET': '\033[0m'
    }
    
    def format(self, record):
        color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        record.levelname = f"{color}{record.levelname}{self.COLORS['RESET']}"
        return super().format(record)

def setup_logger(name: str) -> logging.Logger:
    """Setup logger with colored output"""
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG if settings.DEBUG else logging.INFO)
    
    logger.handlers = []
    
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.DEBUG if settings.DEBUG else logging.INFO)
    
    formatter = ColoredFormatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    handler.setFormatter(formatter)
    
    logger.addHandler(handler)
    return logger
EOF

####################################
# Core - Exceptions
####################################
cat > app/core/exceptions.py <<'EOF'
from fastapi import HTTPException, status

class GatewayException(HTTPException):
    """Base gateway exception"""
    pass

class ServiceNotFoundException(GatewayException):
    def __init__(self, service_name: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Service '{service_name}' not found in registry"
        )

class ServiceUnavailableException(GatewayException):
    def __init__(self, service_name: str, reason: str = None):
        detail = f"Service '{service_name}' is unavailable"
        if reason:
            detail += f": {reason}"
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail
        )

class RateLimitExceededException(GatewayException):
    def __init__(self, retry_after: int = 60):
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later.",
            headers={"Retry-After": str(retry_after)}
        )

class UnauthorizedException(GatewayException):
    def __init__(self, detail: str = "Authentication required"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"}
        )

class ForbiddenException(GatewayException):
    def __init__(self, detail: str = "Insufficient permissions"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail
        )

class ProxyTimeoutException(GatewayException):
    def __init__(self, service_name: str):
        super().__init__(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=f"Timeout while connecting to '{service_name}'"
        )
EOF

cat > app/core/__init__.py <<'EOF'
from .config import settings
from .logger import setup_logger
from .exceptions import (
    GatewayException,
    ServiceNotFoundException,
    ServiceUnavailableException,
    RateLimitExceededException,
    UnauthorizedException,
    ForbiddenException,
    ProxyTimeoutException
)

__all__ = [
    "settings",
    "setup_logger",
    "GatewayException",
    "ServiceNotFoundException",
    "ServiceUnavailableException",
    "RateLimitExceededException",
    "UnauthorizedException",
    "ForbiddenException",
    "ProxyTimeoutException"
]
EOF

####################################
# Utils
####################################
cat > app/utils/helpers.py <<'EOF'
import time
from typing import Dict, Any
from datetime import datetime

def get_timestamp() -> str:
    """Get current timestamp"""
    return datetime.utcnow().isoformat()

def sanitize_headers(headers: Dict[str, str]) -> Dict[str, str]:
    """Remove sensitive headers"""
    sensitive = ['authorization', 'cookie', 'set-cookie']
    return {k: v for k, v in headers.items() if k.lower() not in sensitive}

def extract_client_info(request) -> Dict[str, Any]:
    """Extract client information from request"""
    return {
        "ip": request.client.host if request.client else "unknown",
        "user_agent": request.headers.get("user-agent", "unknown"),
        "method": request.method,
        "path": request.url.path
    }
EOF

cat > app/utils/__init__.py <<'EOF'
from .helpers import get_timestamp, sanitize_headers, extract_client_info

__all__ = ["get_timestamp", "sanitize_headers", "extract_client_info"]
EOF

####################################
# Services - Registry
####################################
cat > app/services/registry.py <<'EOF'
from typing import Dict
import asyncio
import httpx
from app.core import settings, setup_logger, ServiceNotFoundException

logger = setup_logger(__name__)

class ServiceRegistry:
    """Service registry with health checking"""
    
    def __init__(self):
        self._services: Dict[str, Dict] = {}
        self._health_status: Dict[str, str] = {}
        self._load_from_config()
    
    def _load_from_config(self):
        """Load services from configuration"""
        for name, url in settings.SERVICES.items():
            override_url = settings.get_service_url(name)
            final_url = override_url or url
            
            self._services[name] = {
                "url": final_url,
                "enabled": True,
            }
            self._health_status[name] = "unknown"
            
            logger.info(f"Loaded service: {name} -> {final_url}")
    
    def get_service_url(self, service_name: str) -> str:
        """Get service URL by name"""
        if service_name not in self._services:
            raise ServiceNotFoundException(service_name)
        
        service = self._services[service_name]
        if not service["enabled"]:
            raise ServiceNotFoundException(f"{service_name} (disabled)")
        
        return service["url"]
    
    def register_service(self, name: str, url: str):
        """Dynamically register a new service"""
        self._services[name] = {"url": url, "enabled": True}
        self._health_status[name] = "unknown"
        logger.info(f"Service registered: {name} -> {url}")
    
    def get_all_services(self) -> Dict[str, Dict]:
        """Get all registered services"""
        return {
            name: {
                "url": info["url"],
                "enabled": info["enabled"],
                "health": self._health_status.get(name, "unknown")
            }
            for name, info in self._services.items()
        }
    
    async def check_health(self, service_name: str) -> str:
        """Check health of a single service"""
        try:
            url = self.get_service_url(service_name)
            async with httpx.AsyncClient(timeout=settings.HEALTH_CHECK_TIMEOUT) as client:
                response = await client.get(f"{url}/health")
                status = "healthy" if response.status_code == 200 else "unhealthy"
                self._health_status[service_name] = status
                return status
        except Exception as e:
            logger.warning(f"Health check failed for {service_name}: {str(e)}")
            self._health_status[service_name] = "unreachable"
            return "unreachable"
    
    async def check_all_health(self) -> Dict[str, str]:
        """Check health of all services"""
        tasks = [self.check_health(name) for name in self._services.keys()]
        await asyncio.gather(*tasks, return_exceptions=True)
        return self._health_status.copy()

service_registry = ServiceRegistry()
EOF

####################################
# Services - Proxy
####################################
cat > app/services/proxy.py <<'EOF'
import httpx
import asyncio
from fastapi.responses import JSONResponse, Response
from typing import Optional, Dict
from app.core import (
    settings, setup_logger,
    ServiceUnavailableException,
    ProxyTimeoutException
)
from app.services.registry import service_registry
from app.utils import get_timestamp

logger = setup_logger(__name__)

class ProxyService:
    """Advanced proxy service with retry logic"""
    
    def __init__(self):
        self.timeout = settings.PROXY_TIMEOUT
        self.max_retries = settings.PROXY_MAX_RETRIES
        self.retry_delay = settings.PROXY_RETRY_DELAY
    
    async def forward_request(
        self,
        service_name: str,
        path: str,
        method: str,
        headers: Dict[str, str],
        body: Optional[bytes] = None,
        params: Optional[dict] = None,
        user_context: Optional[dict] = None
    ) -> Response:
        """Forward request to target service"""
        service_url = service_registry.get_service_url(service_name)
        full_url = f"{service_url}{path}"
        
        forward_headers = self._prepare_headers(headers, user_context)
        forward_headers['X-Gateway-Timestamp'] = get_timestamp()
        forward_headers['X-Forwarded-For'] = headers.get('x-forwarded-for', '')
        
        logger.info(f"Proxying {method} {full_url}")
        
        # Retry logic
        for attempt in range(self.max_retries):
            try:
                return await self._make_request(
                    method, full_url, forward_headers, body, params
                )
            except httpx.TimeoutException:
                if attempt < self.max_retries - 1:
                    logger.warning(f"Timeout attempt {attempt + 1}, retrying...")
                    await asyncio.sleep(self.retry_delay * (attempt + 1))
                    continue
                else:
                    raise ProxyTimeoutException(service_name)
            except httpx.RequestError as e:
                logger.error(f"Request error: {str(e)}")
                raise ServiceUnavailableException(service_name, str(e))
        
        raise ProxyTimeoutException(service_name)
    
    async def _make_request(
        self, method: str, url: str, headers: Dict[str, str],
        body: Optional[bytes], params: Optional[dict]
    ) -> Response:
        """Make HTTP request to target service"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.request(
                method=method,
                url=url,
                headers=headers,
                content=body,
                params=params,
                follow_redirects=True
            )
            
            content_type = response.headers.get("content-type", "")
            
            if "application/json" in content_type:
                try:
                    content = response.json()
                except:
                    content = {"data": response.text}
                
                return JSONResponse(
                    content=content,
                    status_code=response.status_code,
                    headers=dict(response.headers)
                )
            else:
                return Response(
                    content=response.content,
                    status_code=response.status_code,
                    headers=dict(response.headers),
                    media_type=content_type
                )
    
    def _prepare_headers(
        self, headers: Dict[str, str], user_context: Optional[dict]
    ) -> Dict[str, str]:
        """Prepare headers for forwarding"""
        skip_headers = {
            'host', 'content-length', 'connection',
            'keep-alive', 'transfer-encoding', 'upgrade'
        }
        
        forward_headers = {
            k: v for k, v in headers.items()
            if k.lower() not in skip_headers
        }
        
        if user_context:
            forward_headers['X-User-Id'] = str(user_context.get('user_id', ''))
            forward_headers['X-User-Email'] = str(user_context.get('sub', ''))
            forward_headers['X-User-Role'] = str(user_context.get('role', ''))
        
        forward_headers['X-Forwarded-By'] = 'API-Gateway'
        forward_headers['X-Gateway-Version'] = settings.VERSION
        
        return forward_headers

proxy_service = ProxyService()
EOF

cat > app/services/__init__.py <<'EOF'
from .registry import service_registry
from .proxy import proxy_service

__all__ = ["service_registry", "proxy_service"]
EOF

####################################
# Dependencies - Auth
####################################
cat > app/deps/auth.py <<'EOF'
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from typing import Optional
from app.core import settings, UnauthorizedException

security = HTTPBearer(auto_error=False)

def decode_token(token: str) -> Optional[dict]:
    """Decode JWT token"""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError:
        return None

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Optional[dict]:
    """Optional authentication"""
    if not credentials:
        return None
    
    payload = decode_token(credentials.credentials)
    if not payload:
        raise UnauthorizedException("Invalid token")
    
    return payload

async def require_auth(
    current_user: Optional[dict] = Depends(get_current_user)
) -> dict:
    """Required authentication"""
    if not current_user:
        raise UnauthorizedException()
    return current_user
EOF

cat > app/deps/__init__.py <<'EOF'
from .auth import get_current_user, require_auth

__all__ = ["get_current_user", "require_auth"]
EOF

####################################
# Middleware - Cors
####################################
cat > app/middleware/cors.py <<'EOF'
from fastapi.middleware.cors import CORSMiddleware as FastAPICORS
from app.core import settings

def get_cors_config():
    return dict(
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
    )
EOF

####################################
# Middleware - Rate Limit
####################################
cat > app/middleware/rate_limit.py <<'EOF'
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
EOF

####################################
# Middleware - Logging
####################################
cat > app/middleware/logging.py <<'EOF'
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
EOF

cat > app/middleware/__init__.py <<'EOF'
from .rate_limit import RateLimitMiddleware
from .logging import LoggingMiddleware

__all__ = ["RateLimitMiddleware", "LoggingMiddleware"]
EOF



####################################
# Routes - Proxy
####################################
cat > app/routes/proxy.py <<'EOF'
from fastapi import APIRouter, Request, Depends
from app.services import proxy_service
from app.deps import get_current_user
from typing import Optional

router = APIRouter()

@router.api_route(
    "/api/{service_name}/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"]
)
async def dynamic_proxy(
    service_name: str,
    path: str,
    request: Request,
    current_user: Optional[dict] = Depends(get_current_user)
):
    """Dynamic proxy to any registered service"""
    body = await request.body()
    
    return await proxy_service.forward_request(
        service_name=service_name,
        path=f"/{path}",
        method=request.method,
        headers=dict(request.headers),
        body=body if body else None,
        params=dict(request.query_params),
        user_context=current_user
    )
EOF

cat > app/routes/__init__.py <<'EOF'
from .proxy import router as proxy_router

__all__ = ["proxy_router"]
EOF

####################################
# Main Application
####################################
cat > main.py <<'EOF'
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core import settings, setup_logger
from app.middleware import RateLimitMiddleware, LoggingMiddleware
from app.services import service_registry
from app.routes import proxy_router

logger = setup_logger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan events"""
    logger.info(f"Starting {settings.APP_NAME} v{settings.VERSION}")
    logger.info(f"Loaded {len(service_registry.get_all_services())} services")
    
    health = await service_registry.check_all_health()
    healthy = sum(1 for s in health.values() if s == "healthy")
    logger.info(f"Health check: {healthy}/{len(health)} services healthy")
    
    yield
    
    logger.info(f"Shutting down {settings.APP_NAME}")

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="Production-ready API Gateway",
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)

app.add_middleware(RateLimitMiddleware)
app.add_middleware(LoggingMiddleware)

app.include_router(proxy_router)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

@app.get("/")
async def root():
    """Gateway information"""
    services = service_registry.get_all_services()
    return {
        "gateway": settings.APP_NAME,
        "version": settings.VERSION,
        "status": "running",
        "services": list(services.keys())
    }

@app.get("/health")
async def health_check():
    """Public health check endpoint"""
    health_status = await service_registry.check_all_health()
    services = service_registry.get_all_services()
    
    all_healthy = all(status == "healthy" for status in health_status.values())
    
    return {
        "gateway": "healthy",
        "status": "healthy" if all_healthy else "degraded",
        "services": {
            name: {
                "status": health_status.get(name, "unknown"),
                "url": info["url"],
                "enabled": info["enabled"]
            }
            for name, info in services.items()
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="debug" if settings.DEBUG else "info"
    )
EOF

####################################
# Requirements
####################################
cat > requirements.txt <<'EOF'
fastapi==0.109.0
uvicorn[standard]==0.27.0
httpx==0.26.0
python-jose[cryptography]==3.3.0
pydantic==2.5.3
pydantic-settings==2.1.0
python-multipart==0.0.6
EOF

####################################
# Environment
####################################
cat > .env <<'EOF'
DEBUG=true
SECRET_KEY=dev-secret-key-12345

# Backend services with versioning
SERVICE_AUTH_URL=http://localhost:8001/api/auth/v1
SERVICE_USERS_URL=http://localhost:8001/api/users/v1
SERVICE_PRODUCTS_URL=http://localhost:8001/api/products/v1
SERVICE_ORDERS_URL=http://localhost:8001/api/orders/v1
EOF

####################################
# Dockerfile
####################################
cat > Dockerfile <<'EOF'
FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y gcc && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd -m gateway && chown -R gateway:gateway /app
USER gateway
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
EOF

####################################
# README
####################################
cat > README.md <<'EOF'
# API Gateway

Production-ready API Gateway for microservices.

## Flow

```
Client → Gateway → Backend
  ↓         ↓         ↓
  |    (1) Route    |
  |    (2) Auth     |
  |    (3) Forward  |
  |    (4) Response |
```

## Quick Start

```bash
# Install
pip install -r requirements.txt

# Configure services in .env
SERVICE_AUTH_URL=http://localhost:8001/api/auth/v1

# Run
python main.py
```

## Features

- ✅ Request routing
- ✅ JWT authentication
- ✅ Rate limiting (100 req/min)
- ✅ Health checks
- ✅ Retry logic (3 attempts)
- ✅ Request/response logging
- ✅ CORS support

## Usage

```bash
# Login (via gateway)
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"user_name":"xulor","password":"pass"}'

# Use token
curl http://localhost:8000/api/users/me \
  -H "Authorization: Bearer TOKEN"
```
EOF

echo ""
echo "✅ Gateway created successfully!"
echo ""
echo "🚀 Quick start:"
echo "  cd api-gateway"
echo "  pip install -r requirements.txt"
echo "  python main.py"
echo ""
echo "🔄 Flow:"
echo "  Client → Gateway (8000) → Backend (8001)"