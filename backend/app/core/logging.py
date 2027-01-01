"""
Logging configuration for the application.
"""

from pathlib import Path
import sys

from loguru import logger

from .config import app_settings


def configure_logging() -> list[int]:
    """Configure structured application logging and return added handler IDs."""
    # Remove only loguru's default stderr handler (ID 0) without clearing test sinks.
    try:
        logger.remove(0)
    except ValueError:
        pass

    handler_ids: list[int] = []
    try:
        handler_ids.append(
            logger.add(
                sys.stdout,
                level=app_settings.log_level,
                serialize=True,
                diagnose=False,
                backtrace=False,
                enqueue=True,
            )
        )

        log_file = app_settings.log_file.strip() if app_settings.log_file else ""
        if log_file:
            try:
                log_path = Path(log_file)
                log_path.parent.mkdir(parents=True, exist_ok=True)
                handler_ids.append(
                    logger.add(
                        str(log_path),
                        rotation=app_settings.log_rotation,
                        retention=app_settings.log_retention,
                        level=app_settings.log_level,
                        serialize=True,
                        diagnose=False,
                        backtrace=False,
                        enqueue=True,
                    )
                )
            except (OSError, ValueError) as error:
                logger.warning(
                    "File logging unavailable ({}); continuing with stdout only",
                    type(error).__name__,
                )
    except Exception:
        teardown_logging(handler_ids)
        raise

    return handler_ids


def teardown_logging(handler_ids: list[int]) -> None:
    """Remove only the handlers installed by configure_logging."""
    for handler_id in handler_ids:
        try:
            logger.remove(handler_id)
        except ValueError:
            pass
