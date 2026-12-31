"""Rate limiter and exponential backoff retry decorators using Tenacity and Asyncio."""

import asyncio
import logging
from typing import Any, Callable, TypeVar
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
    AsyncRetrying,
)

logger = logging.getLogger(__name__)

F = TypeVar("F", bound=Callable[..., Any])

# Concurrency semaphore to prevent hammering APIs concurrently across multiple users
_GLOBAL_RATE_SEMAPHORE = asyncio.Semaphore(5)


# Decorator that automatically retries a sync function when it fails
def retry_with_backoff(
    max_attempts: int = 4,
    min_seconds: float = 1.0,
    max_seconds: float = 15.0,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
) -> Callable[[F], F]:
    """Synchronous exponential backoff retry decorator."""
    return retry(
        reraise=True,
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=min_seconds, min=min_seconds, max=max_seconds),
        retry=retry_if_exception_type(exceptions),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    )


# Runs an async function with retries and limits how many run at the same time
async def async_retry_with_backoff(
    func: Callable[..., Any],
    *args: Any,
    max_attempts: int = 4,
    min_seconds: float = 1.0,
    max_seconds: float = 15.0,
    **kwargs: Any,
) -> Any:
    """Execute an async coroutine with tenacity AsyncRetrying exponential backoff."""
    async for attempt in AsyncRetrying(
        reraise=True,
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=min_seconds, min=min_seconds, max=max_seconds),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    ):
        with attempt:
            async with _GLOBAL_RATE_SEMAPHORE:
                return await func(*args, **kwargs)
