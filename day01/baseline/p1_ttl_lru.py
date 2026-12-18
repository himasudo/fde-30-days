"""Baseline Problem 1 (20 minutes, closed book, no AI assistants).

Implement an LRU cache whose entries also expire after `ttl` seconds.

- get(key) returns the value, or None if missing or expired. A successful get
  makes the key the most recently used. Expired keys are removed when seen.
- put(key, value) inserts or updates (updating refreshes both recency and expiry).
  When inserting a NEW key into a full cache: first drop expired entries; if still
  full, evict the least recently used entry.
- `clock` is injectable so tests are deterministic (defaults to time.monotonic).
- get and put must be O(1) on average.

Run the tests:  uv run pytest day01/baseline -q
"""
from __future__ import annotations

import time
from typing import Any, Callable, Hashable


class TTLLRUCache:
    def __init__(self, capacity: int, ttl: float, clock: Callable[[], float] = time.monotonic):
        if capacity <= 0 or ttl <= 0:
            raise ValueError("capacity and ttl must be positive")
        self.capacity = capacity
        self.ttl = ttl
        self.clock = clock
        # TODO: choose your data structure(s)

    def get(self, key: Hashable) -> Any | None:
        raise NotImplementedError

    def put(self, key: Hashable, value: Any) -> None:
        raise NotImplementedError

    def __len__(self) -> int:
        """Number of entries currently stored (expired-but-not-yet-seen entries may count)."""
        raise NotImplementedError
