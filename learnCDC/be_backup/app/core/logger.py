from loguru import logger
import sys
from pathlib import Path
from datetime import datetime
import logging
import os


def setup_logger():
    """
    Cau hinh logger theo moi truong va thiet lap cac sink can thiet.

    Tra ve:
        None
    """
    ROOT_DIR = Path(__file__).resolve().parent.parent.parent
    log_dir = ROOT_DIR / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    logger.remove()

    # Control verbosity via DEBUG env
    debug = os.getenv("DEBUG", "false").lower() == "true"
    file_level = "DEBUG" if debug else "INFO"
    stdout_level = "DEBUG" if debug else "INFO"

    # Single rotating file sink (no duplicates). DEBUG in dev, INFO in prod
    logger.add(
        sink=log_dir / "{time:YYYY-MM-DD}.log",
        rotation="00:00",
        retention="7 days",
        encoding="utf-8",
        level=file_level,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
            "<level>{message}</level>"
        ),
    )

    # Console sink follows DEBUG flag
    logger.add(
        sys.stdout,
        level=stdout_level,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
            "<level>{message}</level>"
        ),
    )

    # Tame noisy third-party loggers (especially for WebSocket handshakes)
    # Reduce h11/websockets/uvicorn access chatter to INFO/WARNING
    noisy_levels = {
        "uvicorn": logging.INFO,
        "uvicorn.error": logging.INFO,
        # Keep access logs at WARNING or disable entirely
        "uvicorn.access": logging.WARNING,
        "h11": logging.WARNING,
        "websockets": logging.WARNING,
        "websockets.server": logging.WARNING,
        "websockets.client": logging.WARNING,
    }
    for name, level in noisy_levels.items():
        logging.getLogger(name).setLevel(level)

    # Optionally disable access logs completely when not in DEBUG
    if not debug:
        logging.getLogger("uvicorn.access").disabled = True


setup_logger()
