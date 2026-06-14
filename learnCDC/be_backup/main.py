import asyncio
from contextlib import asynccontextmanager, suppress
import os

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.routing import APIRoute

from app.core.database import init_postgres, close_postgres
from app.core.exceptions import register_exception_handlers
from app.core.logger import logger
from app.core.middleware import LogMiddleware
from app.modules.auth.controllers import auth_controllers as auth_router
from app.modules.cdc.config import cdc_settings
from app.modules.cdc.handlers.base import BaseHandler
from app.modules.cdc.postgres_listener import PostgresListener
from app.modules.users.controllers import users_controllers as users_router

load_dotenv()
app = FastAPI()

def custom_generate_unique_id(  # tao unique id cho route
    route: APIRoute,            # route FastAPI
) -> str:
    """
    Tao unique ID cho OpenAPI dua tren tag va ten route.

    Tra ve:
        str: Unique ID theo dinh dang "{tag}-{name}".
    """
    #return f"{route.tags[0]}-{route.name}"
    tag = route.tags[0] if route.tags else "default"
    return f"{tag}-{route.name}"

# Initialize Postgres connection pool

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Quan ly vong doi app: khoi dong tai nguyen va giai phong khi tat.

    Tra ve:
        AsyncGenerator: Context manager cho FastAPI lifespan.
    """
    # === STARTUP PHASE ===
    from app.core.database import get_postgres_pool
    # Init PostgreSQL
    await init_postgres()
    app.state.postgres_pool = await get_postgres_pool()

    cdc_listener = None
    cdc_keepalive_task = None
    if cdc_settings.POSTGRES_LISTEN_ENABLED:
        dsn = cdc_settings.POSTGRES_LISTEN_DSN or os.getenv("DB_URL", "")
        if not dsn:
            logger.warning("CDC listener disabled: POSTGRES_LISTEN_DSN/DB_URL is empty.")
        else:
            try:
                cdc_listener = PostgresListener(
                    dsn,
                    channel=cdc_settings.POSTGRES_LISTEN_CHANNEL,
                )
                base_handler = BaseHandler()
                for table in ("users",):
                    cdc_listener.register_handler(table, base_handler)
                await cdc_listener.start()
                cdc_keepalive_task = asyncio.create_task(cdc_listener.keep_alive())
                app.state.cdc_listener = cdc_listener
                app.state.cdc_keepalive_task = cdc_keepalive_task
            except Exception as e:
                logger.error(f"Failed to start CDC listener: {e}", exc_info=True)
    # Server startup log
    print(f"\n🚀 Starting server...")

    yield  # Yield control to FastAPI app

    # === SHUTDOWN PHASE ===
    if cdc_keepalive_task:
        cdc_keepalive_task.cancel()
        with suppress(asyncio.CancelledError):
            await cdc_keepalive_task
    if cdc_listener:
        await cdc_listener.stop()
    await close_postgres()
    print("🧹 PostgreSQL connection pool closed.")

tags_metadata = [
    {"name": "Authentication", "description": "Login, register, token"},
    {"name": "Users", "description": "User profiles and management"},
    {"name": "Health", "description": "Health checks"},
    {"name": "Root", "description": "Root info"},
]

app: FastAPI = FastAPI(
    lifespan=lifespan,
    title="Scholarship Hunter API",
    description="Authentication and User Management API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    generate_unique_id_function=custom_generate_unique_id,
    openapi_tags=tags_metadata,
)

# CORS config
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom middleware
app.add_middleware(LogMiddleware)

# Exception handler
register_exception_handlers(app)

# API routes
api_v1_prefix = "/api/v1"

# Authentication routes
app.include_router(auth_router, prefix=api_v1_prefix, tags=["Authentication"])

# User management routes
app.include_router(users_router, prefix=api_v1_prefix, tags=["Users"])



# Health check endpoints
@app.get("/ping", tags=["Health"])
async def ping():
    """
    Kiem tra suc khoe don gian.

    Tra ve:
        dict: Trang thai he thong.
    """
    return {"message": "pong", "status": "healthy"}

@app.get("/health", tags=["Health"])
async def health_check():
    """
    Kiem tra suc khoe chi tiet voi kiem tra DB.

    Tra ve:
        dict: Trang thai he thong va ket noi database.
    """
    try:
        # Check database connection
        from app.core.database import get_postgres
        pool = await get_postgres()
        async with pool.acquire() as conn:
            await conn.fetchval("SELECT 1")
        
        db_status = "healthy"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"
    
    return {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "database": db_status,
        "version": "1.0.0"
    }

@app.get("/", tags=["Root"])
async def root():
    """
    Tra ve thong tin tong quan ve API.

    Tra ve:
        dict: Thong tin ve endpoint va phien ban.
    """
    return {
        "message": "Welcome to Scholarship Hunter API",
        "description": "Authentication and User Management",
        "version": "1.0.0",
        "available_endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "health": "/health",
            "auth": "/api/v1/auth/*",
            "users": "/api/v1/users/*",
            "cdc": "LISTEN/NOTIFY on users"
        }
    }
# Run server
if __name__ == "__main__":
    port = int(os.getenv("APP_PORT", 8002))
    host = os.getenv("APP_HOST", "127.0.0.1")
    debug = os.getenv("DEBUG", "false").lower() == "true"
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=debug,
        log_level="info" if not debug else "debug",
        access_log=True if debug else False,
    )
    
