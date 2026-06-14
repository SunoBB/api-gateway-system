from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core import settings, setup_logger
from app.middleware import RateLimitMiddleware, LoggingMiddleware
from app.middleware.cors import get_cors_config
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

# Apply CORS middleware with config from cors.py
app.add_middleware(CORSMiddleware, **get_cors_config())

# Apply custom middlewares
app.add_middleware(RateLimitMiddleware)
app.add_middleware(LoggingMiddleware)

# Include routers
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