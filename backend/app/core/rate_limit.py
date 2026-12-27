"""Kayan pencere (sliding window) tabanli istek hiz sinirlama (Rate Limiter)."""

import math
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Callable, Deque, Dict, Optional

from fastapi import Depends, HTTPException, Request, status

from app.core.config import Settings, get_settings


class SlidingWindowRateLimiter:
    """Belirli bir zaman penceresinde istemci basina istek sayisini sinirlar."""

    def __init__(self, window_seconds: int = 60) -> None:
        self.window_seconds = window_seconds
        self._requests: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, max_requests: int) -> None:
        """Istek limitini kontrol eder; asilirsa HTTP 429 firlatir."""
        if max_requests <= 0:
            return

        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            timestamps = self._requests[key]
            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()

            if len(timestamps) >= max_requests:
                retry_after = max(1, math.ceil(self.window_seconds - (now - timestamps[0])))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Istek hiz limiti asildi. Lutfen daha sonra tekrar deneyin.",
                    headers={"Retry-After": str(retry_after)},
                )

            timestamps.append(now)

    def reset(self) -> None:
        """Tum sayaclari sifirlar (ozellikle testler icin)."""
        with self._lock:
            self._requests.clear()


_DEFAULT_LIMITER = SlidingWindowRateLimiter(window_seconds=60)


def get_rate_limiter() -> SlidingWindowRateLimiter:
    """Varsayilan SlidingWindowRateLimiter ornegini dondurur."""
    return _DEFAULT_LIMITER


def rate_limit(
    max_requests: Optional[int] = None,
    scope: Optional[str] = None,
) -> Callable[..., None]:
    """FastAPI endpoint'leri icin hiz sinirlama bagimliligi uretir."""

    def _dependency(
        request: Request,
        settings: Settings = Depends(get_settings),
        limiter: SlidingWindowRateLimiter = Depends(get_rate_limiter),
    ) -> None:
        limit = max_requests if max_requests is not None else settings.RATE_LIMIT_PER_MINUTE
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()
        elif request.client and request.client.host:
            client_ip = request.client.host
        else:
            client_ip = "unknown"

        route_scope = scope or request.url.path
        limiter.check(key=f"{client_ip}:{route_scope}", max_requests=limit)

    return _dependency
