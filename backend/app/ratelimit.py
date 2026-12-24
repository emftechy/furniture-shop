import threading
import time
from collections import deque

from fastapi import HTTPException, Request, status

from .config import get_settings


class RateLimiter:
    """Counts recent attempts per key in memory. Fine for one server process; it resets on restart."""

    def __init__(self) -> None:
        self._hits: dict = {}
        self._lock = threading.Lock()

    def hit(self, key: str, limit: int, window_seconds: int) -> None:
        now = time.monotonic()
        with self._lock:
            attempts = self._hits.setdefault(key, deque())
            while attempts and attempts[0] <= now - window_seconds:
                attempts.popleft()
            if len(attempts) >= limit:
                retry_after = int(window_seconds - (now - attempts[0])) + 1
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many attempts. Please wait a while and try again.",
                    headers={"Retry-After": str(retry_after)},
                )
            attempts.append(now)
            if len(self._hits) > 10000:  # keep memory bounded
                stale = [k for k, q in self._hits.items() if not q or q[-1] < now - 86400]
                for k in stale:
                    del self._hits[k]

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = RateLimiter()


def client_ip(request: Request) -> str:
    if get_settings().trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            # The last entry is the one added by our own proxy, so it cannot be faked by the visitor.
            return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


def limit(name: str, attempts: int, window_seconds: int):
    """Build a dependency that allows `attempts` calls per `window_seconds` from one IP address."""

    def dependency(request: Request) -> None:
        if get_settings().rate_limit_enabled:
            limiter.hit(f"{name}:{client_ip(request)}", attempts, window_seconds)

    return dependency
