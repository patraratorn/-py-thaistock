"""Custom exception hierarchy for py-thaistock."""


class ThaistockError(Exception):
    """Base exception for all py-thaistock errors."""

    def __init__(self, message: str = "", *, symbol: str | None = None) -> None:
        self.symbol = symbol
        prefix = f"[{symbol}] " if symbol else ""
        super().__init__(f"{prefix}{message}")


class ConnectionError(ThaistockError):
    """Network-level failure — cannot reach the data source."""


class RateLimitError(ThaistockError):
    """Rate limited by the data source. Wait and retry."""


class InvalidSymbolError(ThaistockError):
    """The symbol was not found on the Stock Exchange of Thailand."""


class DataNotAvailableError(ThaistockError):
    """Requested data exists conceptually but is not available for this symbol or period."""


class ParseError(ThaistockError):
    """Failed to parse the response from a data source (likely upstream HTML changed)."""


class CacheError(ThaistockError):
    """Cache backend operation failed."""
