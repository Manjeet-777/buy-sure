"""Thread-safe sliding-window rate limiter for inbound endpoints and outbound API calls."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Callable, Deque, Dict


class SlidingWindowRateLimiter:
    """In-memory sliding-window rate limiter (per key over a 60-second window)."""

    def __init__(self, window_seconds: float = 60.0, clock: Callable[[], float] = time.monotonic) -> None:
        self._window_seconds = window_seconds
        self._clock = clock
        self._events: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int) -> bool:
        """Record an event if under limit; return True if allowed, False if throttled."""
        if limit <= 0:
            return False
        now = self._clock()
        cutoff = now - self._window_seconds
        with self._lock:
            bucket = self._events[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                return False
            bucket.append(now)
            return True

    def reset(self) -> None:
        """Clear all tracked rate-limit windows (primarily for tests)."""
        with self._lock:
            self._events.clear()


inbound_rate_limiter = SlidingWindowRateLimiter(window_seconds=60.0)
outbound_rate_limiter = SlidingWindowRateLimiter(window_seconds=60.0)
