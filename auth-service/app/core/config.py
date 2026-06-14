from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "Auth Service"
    SECRET_KEY: str = "your-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    DATABASE_URL: str = "postgresql://user:pass@db:5432/auth_db"
    
    class Config:
        env_file = ".env"

settings = Settings()
