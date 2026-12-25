"""A small in-memory rate limiter (sliding window), used as a FastAPI dependency.

Counts live in the server process, so they reset on restart and aren't shared
between several worker processes. That's enough to slow down password guessing
and runaway clients on a single server; use Redis or a proxy for more.
"""

import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable

from fastapi import Request

from app.core.config import settings
from app.core.errors import ApiError

WINDOW_SECONDS = 60


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def hit(self, key: str, limit: int, window: float = WINDOW_SECONDS) -> float | None:
        """Record a request. Returns None if allowed, else the seconds until the next one is allowed."""
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] <= now - window:
                hits.popleft()
            if len(hits) >= limit:
                return hits[0] + window - now
            hits.append(now)
            return None

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = RateLimiter()


def client_ip(request: Request) -> str:
    # The direct peer. X-Forwarded-For is not trusted: anyone can send it.
    return request.client.host if request.client else "unknown"


def check(key: str, limit: int) -> None:
    if not settings.rate_limit_enabled:
        return
    retry_after = limiter.hit(key, limit)
    if retry_after is not None:
        seconds = max(1, int(retry_after + 0.999))
        raise ApiError(
            429,
            "rate_limited",
            f"Too many requests. Please wait {seconds} seconds and try again.",
            headers={"Retry-After": str(seconds)},
        )


def limit_by_ip(name: str, get_limit: Callable[[], int]) -> Callable[[Request], None]:
    """Dependency: at most get_limit() requests per minute from one IP address to this endpoint."""

    def dependency(request: Request) -> None:
        check(f"{name}:ip:{client_ip(request)}", get_limit())

    return dependency
