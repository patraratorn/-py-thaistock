"""Dividend data — history, calendar, upcoming XD dates."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from py_thaistock.core.session import Session


class Dividend:
    """Access dividend data for Thai listed companies.

    Provides dividend history, upcoming XD dates, and dividend calendars.

    Don't instantiate directly — use :attr:`ThaistockClient.dividend`.
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self._cache = session.cache

    def history(self, symbol: str, raw: bool = False):
        """Get dividend payment history for a stock.

        Args:
            symbol: Stock symbol, e.g. ``"PTT"``.
            raw: If True, return raw list of dicts instead of DataFrame.
        """
        from py_thaistock.dividend.dividends import get_dividend_history

        return get_dividend_history(self._session, symbol, raw=raw)

    def upcoming(self, raw: bool = False):
        """Get a list of upcoming XD (ex-dividend) dates across the market.

        Args:
            raw: If True, return raw list of dicts instead of DataFrame.
        """
        from py_thaistock.dividend.dividends import get_upcoming_dividends

        return get_upcoming_dividends(self._session, raw=raw)

    def calendar(self, year: int | None = None, raw: bool = False):
        """Get dividend calendar for a given year.

        Args:
            year: Calendar year (defaults to current year).
            raw: If True, return raw list of dicts instead of DataFrame.
        """
        from py_thaistock.dividend.dividends import get_dividend_calendar

        return get_dividend_calendar(self._session, year=year, raw=raw)
