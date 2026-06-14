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
