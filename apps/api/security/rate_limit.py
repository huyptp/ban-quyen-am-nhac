"""Sliding-Window Rate Limiter: Bounded In-Memory (Local/Test) + Pooled Upstash Redis REST (Staging/Prod).

Mitigates IF-08:
- Enforces MAX_BUCKETS cap + periodic TTL pruning to prevent unbounded RAM growth.
- Reuses a shared persistent httpx.Client for Upstash Redis REST calls.
"""

from __future__ import annotations

import logging
import threading
import time
from collections import OrderedDict, deque

import httpx

logger = logging.getLogger("tuneright.rate_limit")


class RateLimiter:
    """Thread-safe sliding window rate limiter with bounded memory and pooled Upstash REST backend."""

    MAX_BUCKETS: int = 10_000

    def __init__(
        self,
        *,
        upstash_url: str = "",
        upstash_token: str = "",
        max_buckets: int = MAX_BUCKETS,
    ) -> None:
        self._upstash_url = upstash_url.rstrip("/")
        self._upstash_token = upstash_token.strip()
        self._max_buckets = max(16, max_buckets)
        self._lock = threading.Lock()
        # key -> (window_seconds, deque[monotonic_ts])
        self._buckets: OrderedDict[str, tuple[int, deque[float]]] = OrderedDict()
        self._ops_since_prune = 0
        self._http_client: httpx.Client | None = (
            httpx.Client(
                timeout=1.5,
                headers={"Authorization": f"Bearer {self._upstash_token}"},
            )
            if self.uses_redis
            else None
        )

    @property
    def uses_redis(self) -> bool:
        return bool(self._upstash_url and self._upstash_token)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()
            self._ops_since_prune = 0

    def close(self) -> None:
        if self._http_client is not None:
            try:
                self._http_client.close()
            except Exception as exc:
                logger.debug("RateLimiter HTTP client close error: %s", exc)
            self._http_client = None

    def _prune_locked(self, now: float) -> None:
        expired_keys: list[str] = []
        for k, (win_sec, dq) in self._buckets.items():
            cutoff = now - win_sec
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if not dq:
                expired_keys.append(k)
        for k in expired_keys:
            self._buckets.pop(k, None)
        while len(self._buckets) > self._max_buckets:
            self._buckets.popitem(last=False)

    def _check_memory(self, key: str, max_requests: int, window_seconds: int) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            self._ops_since_prune += 1
            if self._ops_since_prune >= 256 or len(self._buckets) >= self._max_buckets:
                self._prune_locked(now)
                self._ops_since_prune = 0

            entry = self._buckets.get(key)
            if entry is None:
                dq: deque[float] = deque()
                self._buckets[key] = (window_seconds, dq)
                while len(self._buckets) > self._max_buckets:
                    self._buckets.popitem(last=False)
            else:
                _, dq = entry
                self._buckets.move_to_end(key)
                self._buckets[key] = (window_seconds, dq)

            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= max_requests:
                retry_after = max(1, int(window_seconds - (now - dq[0])) + 1)
                return False, retry_after
            dq.append(now)
            return True, 0

    def _check_upstash(self, key: str, max_requests: int, window_seconds: int) -> tuple[bool, int]:
        """Window counter via pooled Upstash REST client; falls back to bounded memory on transient outage."""
        if self._http_client is None:
            return self._check_memory(key, max_requests, window_seconds)
        now_window = int(time.time() // window_seconds)
        redis_key = f"tr:rl:{key}:{now_window}"
        try:
            resp = self._http_client.post(
                f"{self._upstash_url}/pipeline",
                json=[
                    ["INCR", redis_key],
                    ["EXPIRE", redis_key, window_seconds + 5],
                ],
            )
            resp.raise_for_status()
            data = resp.json()
            count = int(data[0].get("result", 1))
            if count > max_requests:
                remaining = window_seconds - (int(time.time()) % window_seconds)
                return False, max(1, remaining)
            return True, 0
        except Exception:
            return self._check_memory(key, max_requests, window_seconds)

    def check(self, key: str, max_requests: int, window_seconds: int) -> tuple[bool, int]:
        if self.uses_redis:
            return self._check_upstash(key, max_requests, window_seconds)
        return self._check_memory(key, max_requests, window_seconds)
