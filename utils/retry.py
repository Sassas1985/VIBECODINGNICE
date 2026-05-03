import asyncio
import functools
import logging
from typing import Callable, Type

logger = logging.getLogger(__name__)


def with_retry(
    max_attempts: int = 2,
    delay: float = 3.0,
    exceptions: tuple[Type[Exception], ...] = (Exception,),
):
    """Retry decorator for async functions. Waits `delay` seconds between attempts."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            last_exc: Exception | None = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as exc:
                    last_exc = exc
                    if attempt < max_attempts:
                        logger.warning(
                            "Attempt %d/%d failed for %s: %s. Retrying in %.1fs...",
                            attempt, max_attempts, func.__name__, exc, delay,
                        )
                        await asyncio.sleep(delay)
                    else:
                        logger.error(
                            "All %d attempts failed for %s: %s",
                            max_attempts, func.__name__, exc,
                        )
            raise last_exc  # type: ignore[misc]
        return wrapper
    return decorator
