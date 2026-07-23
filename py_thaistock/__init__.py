"""
py-thaistock — Python library for Thai stock market data.

Usage::

    from py_thaistock import ThaistockClient

    client = ThaistockClient()
    df = client.market.listings()
    df = client.price.quote("PTT")
"""

from py_thaistock._version import __version__
from py_thaistock.core.client import ThaistockClient
from py_thaistock.core.exceptions import (
    ConnectionError,
    DataNotAvailableError,
    InvalidSymbolError,
    ParseError,
    RateLimitError,
    ThaistockError,
)

__all__ = [
    "ThaistockClient",
    "ThaistockError",
    "ConnectionError",
    "RateLimitError",
    "InvalidSymbolError",
    "DataNotAvailableError",
    "ParseError",
    "__version__",
]
