"""Corporate data — major shareholders, insider trades."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from py_thaistock.core.session import Session


class Corporate:
    """Access corporate governance data for Thai listed companies.

    Provides major shareholder lists and insider trading reports.

    Don't instantiate directly — use :attr:`ThaistockClient.corporate`.
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self._cache = session.cache

    def major_shareholders(self, symbol: str, raw: bool = False):
        """Get the top major shareholders for a company.

        Args:
            symbol: Stock symbol, e.g. ``"PTT"``.
            raw: If True, return raw list of dicts instead of DataFrame.
        """
        from py_thaistock.corporate.shareholders import get_major_shareholders

        return get_major_shareholders(self._session, symbol, raw=raw)

    def insider_trades(
        self,
        symbol: str | None = None,
        start: str | None = None,
        end: str | None = None,
        raw: bool = False,
    ):
        """Get insider trading (แบบ 59-2) reports.

        Args:
            symbol: Optional stock symbol to filter.
            start: Start date in ISO format ``"YYYY-MM-DD"``.
            end: End date in ISO format ``"YYYY-MM-DD"``.
            raw: If True, return raw list of dicts instead of DataFrame.
        """
        from py_thaistock.corporate.insider import get_insider_trades

        return get_insider_trades(
            self._session, symbol=symbol, start=start, end=end, raw=raw
        )
