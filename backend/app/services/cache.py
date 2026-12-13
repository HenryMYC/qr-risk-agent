"""Small process-local TTL cache for stable backend observations."""

from collections import OrderedDict
from dataclasses import dataclass
import time
from threading import RLock
from typing import Callable, Generic, Optional, TypeVar


Value = TypeVar("Value")


@dataclass(frozen=True)
class _Entry(Generic[Value]):
    value: Value
    expires_at: float


class TTLCache(Generic[Value]):
    """Thread-safe bounded cache; entries disappear after their TTL."""

    def __init__(
        self,
        *,
        max_entries: int = 128,
        ttl_seconds: float = 300.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if max_entries <= 0:
            raise ValueError("max_entries must be positive")
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        self._max_entries = max_entries
        self._ttl_seconds = ttl_seconds
        self._clock = clock
        self._items: OrderedDict[str, _Entry[Value]] = OrderedDict()
        self._lock = RLock()

    def get(self, key: str) -> Optional[Value]:
        now = self._clock()
        with self._lock:
            entry = self._items.get(key)
            if entry is None:
                return None
            if entry.expires_at <= now:
                del self._items[key]
                return None
            self._items.move_to_end(key)
            return entry.value

    def put(self, key: str, value: Value) -> None:
        with self._lock:
            self._items[key] = _Entry(
                value=value,
                expires_at=self._clock() + self._ttl_seconds,
            )
            self._items.move_to_end(key)
            while len(self._items) > self._max_entries:
                self._items.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._items.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)
