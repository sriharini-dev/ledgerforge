import time
from typing import Any, Dict, Optional, Tuple

class SimpleTTLCache:
    def __init__(self, default_ttl_seconds: int = 60):
        self._store: Dict[str, Tuple[float, Any]] = {}
        self._default_ttl = default_ttl_seconds

    def get(self, key: str) -> Optional[Any]:
        if key not in self._store:
            return None
        expire_at, value = self._store[key]
        if time.time() > expire_at:
            del self._store[key]
            return None
        return value

    def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
        self._store[key] = (time.time() + ttl, value)

    def clear(self) -> None:
        self._store.clear()

report_cache = SimpleTTLCache(default_ttl_seconds=60)
