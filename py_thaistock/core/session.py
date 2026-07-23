"""HTTP session pool and cache layer shared across all data modules."""

from __future__ import annotations

import httpx

from py_thaistock.utils.cache import CacheManager
from py_thaistock.utils.http import create_http_client


class Session:
    """Holds the shared HTTP client and cache manager.

    Each :class:`ThaistockClient` creates one Session. All sub-modules
    (price, fundamental, market, etc.) receive this session and use it
    for outgoing requests and caching.

    Args:
        timeout: HTTP request timeout in seconds.
        proxy: Optional proxy URL.
        cache_dir: Optional cache directory path.
    """

    def __init__(
        self,
        timeout: float = 30.0,
        proxy: str | None = None,
        cache_dir: str | None = None,
    ) -> None:
        self._http_client: httpx.Client = create_http_client(
            timeout=timeout, proxy=proxy
        )
        self._cache: CacheManager = CacheManager(cache_dir=cache_dir)

    @property
    def http(self) -> httpx.Client:
        """The shared httpx.Client."""
        return self._http_client

    @property
    def cache(self) -> CacheManager:
        """The shared CacheManager."""
        return self._cache

    def close(self) -> None:
        """Close the HTTP client and cache."""
        self._http_client.close()
        self._cache.close()
