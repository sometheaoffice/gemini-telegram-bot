"""
Simple in-memory sliding-window rate limiter, per user.
"""

import time
import asyncio


class RateLimiter:
    def __init__(self, max_requests: int, window_seconds: int):
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._requests: dict[int, list[float]] = {}
        self._lock = asyncio.Lock()

    async def allow(self, user_id: int) -> bool:
        """
        Returns True if this user is allowed to make a request right now,
        False if they've exceeded max_requests within window_seconds.
        """
        now = time.monotonic()
        async with self._lock:
            timestamps = self._requests.setdefault(user_id, [])

            # Drop timestamps outside the current window — this is what
            # makes it a SLIDING window rather than a fixed one that
            # resets all at once.
            cutoff = now - self._window_seconds
            timestamps[:] = [t for t in timestamps if t > cutoff]

            if len(timestamps) >= self._max_requests:
                return False

            timestamps.append(now)
            return True