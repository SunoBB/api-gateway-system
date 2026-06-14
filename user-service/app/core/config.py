from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "User Service"
    DATABASE_URL: str = "postgresql://user:pass@db:5432/user_db"
    
    class Config:
        env_file = ".env"

settings = Settings()
