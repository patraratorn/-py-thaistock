"""Price data — real-time quotes and historical OHLCV."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from py_thaistock.core.session import Session


class Price:
    """Access price data for Thai stocks.

    Provides real-time (delayed) quotes and historical OHLCV data.

    Don't instantiate directly — use :attr:`ThaistockClient.price`.
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self._cache = session.cache

    def quote(self, symbol: str, raw: bool = False):
        """Get a real-time (delayed) quote for a stock.

        Args:
            symbol: Stock symbol, e.g. ``"PTT"``.
            raw: If True, return raw dict instead of DataFrame.
        """
        from py_thaistock.price.quote import get_quote

        return get_quote(self._session, symbol, raw=raw)

    def quotes(self, symbols: list[str], raw: bool = False):
        """Get real-time quotes for multiple stocks.

        Args:
            symbols: List of stock symbols.
            raw: If True, return raw list of dicts instead of DataFrame.
        """
        from py_thaistock.price.quote import get_quotes

        return get_quotes(self._session, symbols, raw=raw)

    def history(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        interval: str = "1d",
        raw: bool = False,
    ):
        """Get historical OHLCV data.

        Args:
            symbol: Stock symbol, e.g. ``"PTT"``.
            start: Start date in ISO format ``"YYYY-MM-DD"``. Defaults to 1 year ago.
            end: End date in ISO format ``"YYYY-MM-DD"``. Defaults to today.
            interval: Data interval — ``"1d"``, ``"1w"``, or ``"1m"``.
            raw: If True, return raw list of dicts instead of DataFrame.
        """
        from py_thaistock.price.historical import get_history

        return get_history(
            self._session,
            symbol,
            start=start,
            end=end,
            interval=interval,
            raw=raw,
        )
