"""Persistent TTL cache layer backed by diskcache (SQLite)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

import diskcache


class CacheManager:
    """Manages a diskcache-based cache with TTL support.

    Args:
        cache_dir: Path to the cache directory. Defaults to a platform-appropriate
                   location under the user's cache directory.
    """

    def __init__(self, cache_dir: str | None = None) -> None:
        import os
        import platform

        if cache_dir is None:
            if platform.system() == "Windows":
                base = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
            elif platform.system() == "Darwin":
                base = os.path.expanduser("~/Library/Caches")
            else:
                base = os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache"))
            cache_dir = os.path.join(base, "py-thaistock")

        self._cache = diskcache.Cache(cache_dir)

    def _make_key(self, func_name: str, *args: Any, **kwargs: Any) -> str:
        """Generate a deterministic cache key from function name and arguments."""
        raw = json.dumps(
            {"func": func_name, "args": args, "kwargs": kwargs},
            sort_keys=True,
            default=str,
        )
        return hashlib.sha256(raw.encode()).hexdigest()

    def get(self, func_name: str, *args: Any, **kwargs: Any) -> Any | None:
        """Retrieve a cached value. Returns None on miss."""
        key = self._make_key(func_name, *args, **kwargs)
        return self._cache.get(key, default=None)

    def set(
        self,
        func_name: str,
        *args: Any,
        value: Any,
        ttl: int = 60,
        **kwargs: Any,
    ) -> None:
        """Store a value in the cache with a TTL in seconds."""
        key = self._make_key(func_name, *args, **kwargs)
        self._cache.set(key, value, expire=ttl)

    def clear(self) -> None:
        """Remove all cached entries."""
        self._cache.clear()

    def close(self) -> None:
        """Close the cache backend."""
        self._cache.close()

    @property
    def size(self) -> int:
        """Number of entries currently in the cache."""
        return len(self._cache)
