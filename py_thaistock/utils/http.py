"""HTTP client factory and helpers."""

from __future__ import annotations

from typing import Any

import httpx

USER_AGENT = "py-thaistock/0.1.0 (+https://github.com/pythaistock/py-thaistock)"

DEFAULT_TIMEOUT = 30.0
DEFAULT_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
    "Accept-Language": "th,en;q=0.9",
}


def create_http_client(
    timeout: float = DEFAULT_TIMEOUT,
    headers: dict[str, str] | None = None,
    proxy: str | None = None,
) -> httpx.Client:
    """Create a pre-configured synchronous httpx Client.

    Args:
        timeout: Request timeout in seconds.
        headers: Extra headers to merge with defaults.
        proxy: Optional HTTP proxy URL.

    Returns:
        A ready-to-use httpx.Client.
    """
    merged_headers = {**DEFAULT_HEADERS, **(headers or {})}
    client = httpx.Client(
        timeout=httpx.Timeout(timeout),
        headers=merged_headers,
        follow_redirects=True,
        proxy=proxy,
    )
    return client


def safe_get_json(client: httpx.Client, url: str, **kwargs: Any) -> dict[str, Any]:
    """Perform a GET request and parse the response as JSON.

    Args:
        client: An httpx.Client instance.
        url: The URL to fetch.
        **kwargs: Additional arguments passed to client.get().

    Returns:
        Parsed JSON dict.

    Raises:
        ConnectionError: On network failure or non-200 status.
        ParseError: On invalid JSON.
    """
    from py_thaistock.core.exceptions import ConnectionError, ParseError

    try:
        response = client.get(url, **kwargs)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as e:
        raise ConnectionError(
            f"HTTP {e.response.status_code} from {url}", symbol=None
        ) from e
    except httpx.RequestError as e:
        raise ConnectionError(f"Failed to connect to {url}: {e}", symbol=None) from e
    except ValueError as e:
        raise ParseError(f"Invalid JSON from {url}: {e}") from e


def safe_get_html(client: httpx.Client, url: str, **kwargs: Any) -> str:
    """Perform a GET request and return the response text (HTML).

    Args:
        client: An httpx.Client instance.
        url: The URL to fetch.
        **kwargs: Additional arguments passed to client.get().

    Returns:
        Response body as string.

    Raises:
        ConnectionError: On network failure or non-200 status.
    """
    from py_thaistock.core.exceptions import ConnectionError

    try:
        response = client.get(url, **kwargs)
        response.raise_for_status()
        return response.text
    except httpx.HTTPStatusError as e:
        raise ConnectionError(
            f"HTTP {e.response.status_code} from {url}", symbol=None
        ) from e
    except httpx.RequestError as e:
        raise ConnectionError(f"Failed to connect to {url}: {e}", symbol=None) from e
