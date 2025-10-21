import time
import functools
from typing import Any, Callable, TypeVar
import structlog
from structlog.stdlib import LoggerFactory

from src.utils.config import settings


def configure_logging() -> None:
    if settings.app.log_format == "json":
        processors = [
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer()
        ]
    else:
        processors = [
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer()
        ]
    
    structlog.configure(
        processors=processors,
        logger_factory=LoggerFactory(),
        cache_logger_on_first_use=True,
    )


configure_logging()


def get_logger(name: str) -> structlog.BoundLogger:
    return structlog.get_logger(name)


F = TypeVar('F', bound=Callable[..., Any])


def log_execution(func: F) -> F:
    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        logger = get_logger(func.__module__)
        logger.info(
            "function_called",
            function=func.__name__,
            args_count=len(args),
            kwargs_keys=list(kwargs.keys())
        )
        result = func(*args, **kwargs)
        logger.info(
            "function_completed",
            function=func.__name__
        )
        return result
    return wrapper


def log_errors(func: F) -> F:
    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        logger = get_logger(func.__module__)
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(
                "function_error",
                function=func.__name__,
                error_type=type(e).__name__,
                error_message=str(e),
                exc_info=True
            )
            raise
    return wrapper


def track_performance(func: F) -> F:
    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        logger = get_logger(func.__module__)
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            duration = time.time() - start_time
            logger.info(
                "performance_metric",
                function=func.__name__,
                duration_seconds=duration
            )
            return result
        except Exception as e:
            duration = time.time() - start_time
            logger.error(
                "performance_metric_error",
                function=func.__name__,
                duration_seconds=duration,
                error_type=type(e).__name__
            )
            raise
    return wrapper

