import os
import asyncpg
from loguru import logger
from typing import Optional
import asyncio
from dotenv import load_dotenv

from app.core.utils import get_env_int

_pool: Optional[asyncpg.Pool] = None
load_dotenv(".env")
MAX_RETRIES: int = get_env_int("DB_MAX_RETRIES", 3)
RETRY_DELAY: int = get_env_int("DB_RETRY_DELAY", 5)
CONNECTION_TIMEOUT: int = get_env_int("DB_CONNECTION_TIMEOUT", 30)

DB_HOST: str = os.getenv("DB_HOST", "")
DB_USER = os.getenv("DB_USER", "")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "")
DB_PORT = os.getenv("DB_PORT", "")


async def init_postgres() -> None:
    """
    Initialize the PostgreSQL connection pool with retry logic and proper timeout settings.
    """
    global conn_pool
    connection_event = asyncio.Event()

    async def try_connect():
        global _pool
        if _pool:
            return _pool
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                logger.info(
                    f"Initializing PostgreSQL connection pool... (Attempt {attempt}/{MAX_RETRIES})"
                )
                dsn = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
                _pool = await asyncpg.create_pool(
                    dsn=dsn,
                    min_size=5,
                    max_size=20,
                    command_timeout=CONNECTION_TIMEOUT,
                    server_settings={
                        "application_name": "otp_service",
                        "statement_timeout": str(
                            CONNECTION_TIMEOUT * 1000
                        ),  # milliseconds
                    },
                )
                logger.info("PostgreSQL connection pool created successfully.")
                return _pool
            except Exception as e:
                logger.error(
                    f"Error initializing PostgreSQL connection pool (Attempt {attempt}/{MAX_RETRIES}): {e}"
                )
                if attempt < MAX_RETRIES:
                    logger.info(f"Retrying in {RETRY_DELAY} seconds...")
                    await asyncio.sleep(RETRY_DELAY)
                else:
                    logger.error(
                        "Max retries reached. Could not establish database connection."
                    )
                    raise

    async def connection_task():
        _pool = await try_connect()
        connection_event.set()

    await connection_task()
    await connection_event.wait()
    if _pool is None:
        raise ConnectionError("Failed to initialize PostgreSQL connection pool.")


def get_postgres() -> asyncpg.Pool:
    """
    Get a reference to the PostgreSQL connection pool.

    Returns
    -------
    asyncpg.Pool
        The connection pool object to the PostgreSQL database.
    """
    if _pool is None:
        logger.error("Connection pool is not initialized.")
        raise ConnectionError("PostgreSQL connection pool is not initialized.")
    try:
        return _pool
    except Exception as e:
        logger.error(f"Failed to return PostgreSQL connection pool: {e}")
        raise


async def close_postgres() -> None:
    """
    Close the PostgreSQL connection pool.
    """
    global _pool
    if _pool:
        try:
            logger.info("Closing PostgreSQL connection pool...")
            await _pool.close()
            _pool = None
            logger.info("PostgreSQL connection pool closed successfully.")
        except Exception as e:
            logger.error(f"Error closing PostgreSQL connection pool: {e}")
            raise
    else:
        logger.warning("PostgreSQL connection pool was not initialized.")
