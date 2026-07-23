"""Reusable decorators for retry logic and caching."""

from __future__ import annotations

import functools
import time
from collections.abc import Callable
from typing import Any, ParamSpec, TypeVar

import tenacity

from py_thaistock.core.exceptions import ConnectionError, RateLimitError

P = ParamSpec("P")
R = TypeVar("R")


def retry_on_failure(
    max_attempts: int = 3,
    min_wait: float = 1.0,
    max_wait: float = 30.0,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Decorator: retry a function on ConnectionError or RateLimitError.

    Uses exponential backoff between min_wait and max_wait seconds.

    Args:
        max_attempts: Maximum number of attempts before giving up.
        min_wait: Minimum wait between attempts in seconds.
        max_wait: Maximum wait between attempts in seconds.
    """
    retryer = tenacity.Retrying(
        retry=tenacity.retry_if_exception_type((ConnectionError, RateLimitError)),
        wait=tenacity.wait_exponential(min=min_wait, max=max_wait),
        stop=tenacity.stop_after_attempt(max_attempts),
        reraise=True,
    )

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            return retryer(func, *args, **kwargs)

        return wrapper

    return decorator


def cache_result(ttl: int = 60) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Decorator: cache the result of a function with a TTL.

    The cache key is derived from the function's qualified name and arguments.
    Requires the owning instance to have a ``_cache`` attribute (a CacheManager).

    Args:
        ttl: Cache time-to-live in seconds.
    """

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            self = args[0] if args else None
            cache = getattr(self, "_cache", None)
            if cache is None:
                return func(*args, **kwargs)

            cached = cache.get(func.__qualname__, *args[1:], **kwargs)
            if cached is not None:
                return cached

            result = func(*args, **kwargs)
            cache.set(func.__qualname__, *args[1:], value=result, ttl=ttl, **kwargs)
            return result

        return wrapper

    return decorator


class RateLimiter:
    """Simple token-bucket rate limiter.

    Args:
        calls: Number of calls allowed per period.
        period: Period in seconds.
    """

    def __init__(self, calls: int, period: float) -> None:
        self._calls = calls
        self._period = period
        self._tokens = calls
        self._last_refill = time.monotonic()
        self._max_tokens = calls

    def acquire(self) -> float:
        """Try to acquire a token. Returns seconds to wait (0 if allowed).

        Returns:
            0.0 if the call is allowed immediately, otherwise the
        number of seconds to wait before the next token is available.
        """
        now = time.monotonic()
        elapsed = now - self._last_refill
        refill_tokens = elapsed * (self._calls / self._period)
        self._tokens = min(self._max_tokens, self._tokens + refill_tokens)
        self._last_refill = now

        if self._tokens >= 1.0:
            self._tokens -= 1.0
            return 0.0

        wait = (1.0 - self._tokens) * (self._period / self._calls)
        return wait
