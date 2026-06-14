from pydantic_settings import BaseSettings, SettingsConfigDict

class CDCSettings(BaseSettings):
    # Kafka Configuration
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_GROUP_ID: str = "scholarship-cdc-consumer"
    KAFKA_TOPICS: list[str] = [
        "dbserver1.public.scholarships",
        "dbserver1.public.applications",
        "dbserver1.public.users",
        "dbserver1.public.notifications"
    ]
    
    # Consumer Configuration
    KAFKA_AUTO_COMMIT_INTERVAL_MS: int = 5000
    KAFKA_MAX_POLL_RECORDS: int = 100
    KAFKA_SESSION_TIMEOUT_MS: int = 30000
    
    # Retry Configuration
    CDC_RETRY_MAX_ATTEMPTS: int = 3
    CDC_RETRY_BACKOFF_MS: int = 1000
    
    # Enable/Disable CDC
    CDC_ENABLED: bool = True

    # Postgres LISTEN/NOTIFY
    POSTGRES_LISTEN_ENABLED: bool = True
    POSTGRES_LISTEN_CHANNEL: str = "db_changes"
    POSTGRES_LISTEN_DSN: str = ""
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

cdc_settings = CDCSettings()
