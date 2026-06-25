"""
Phoenix AI — Logging Configuration
Uses loguru for structured, colored logging.
"""
import sys
from loguru import logger


def setup_logger(debug: bool = False) -> None:
    """Configure loguru logger for Phoenix."""
    logger.remove()  # Remove default handler

    level = "DEBUG" if debug else "INFO"

    # Console handler — colored, human-readable
    logger.add(
        sys.stdout,
        level=level,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{line}</cyan> — "
            "<level>{message}</level>"
        ),
        colorize=True,
    )

    # File handler — full detail for debugging
    logger.add(
        "./data/phoenix.log",
        level="DEBUG",
        rotation="10 MB",
        retention="7 days",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{line} — {message}",
        encoding="utf-8",
    )


__all__ = ["logger", "setup_logger"]
