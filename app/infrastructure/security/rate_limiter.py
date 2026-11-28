from collections.abc import MutableMapping
from datetime import datetime, timedelta, timezone
from threading import Lock

from app.domain.errors import RateLimitExceeded
from app.domain.ports import RateLimitPort


class InMemoryRateLimiter(RateLimitPort):
    def __init__(self) -> None:
        self._events: MutableMapping[str, list[datetime]] = {}
        self._lock = Lock()

    def check(self, scope: str, key: str, limit: int, window_seconds: int) -> None:
        now = datetime.now(timezone.utc)
        bucket = f"{scope}:{key}"
        with self._lock:
            events = [event for event in self._events.get(bucket, []) if now - event < timedelta(seconds=window_seconds)]
            if len(events) >= limit:
                self._events[bucket] = events
                raise RateLimitExceeded(retry_after=window_seconds)
            events.append(now)
            self._events[bucket] = events


rate_limiter = InMemoryRateLimiter()
