"""Fundamental data — company profiles, financial statements, ratios."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from py_thaistock.core.session import Session


class Fundamental:
    """Access fundamental data for Thai listed companies.

    Provides company profiles, financial statements (income statement,
    balance sheet, cash flow), and key financial ratios.

    Don't instantiate directly — use :attr:`ThaistockClient.fundamental`.
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self._cache = session.cache

    def profile(self, symbol: str, raw: bool = False):
        """Get a company's profile and key statistics.

        Args:
            symbol: Stock symbol, e.g. ``"PTT"``.
            raw: If True, return raw dict instead of DataFrame.
        """
        from py_thaistock.fundamental.profile import get_profile

        return get_profile(self._session, symbol, raw=raw)

    def income_statement(
        self,
        symbol: str,
        period: str = "quarterly",
        raw: bool = False,
    ):
        """Get a company's income statement (งบกำไรขาดทุน).

        Args:
            symbol: Stock symbol, e.g. ``"PTT"``.
            period: ``"quarterly"`` or ``"annual"``.
            raw: If True, return raw list of dicts instead of DataFrame.
        """
        from py_thaistock.fundamental.statements import get_income_statement

        return get_income_statement(self._session, symbol, period=period, raw=raw)

    def balance_sheet(
        self,
        symbol: str,
        period: str = "quarterly",
        raw: bool = False,
    ):
        """Get a company's balance sheet (งบดุล).

        Args:
            symbol: Stock symbol, e.g. ``"PTT"``.
            period: ``"quarterly"`` or ``"annual"``.
            raw: If True, return raw list of dicts instead of DataFrame.
        """
        from py_thaistock.fundamental.statements import get_balance_sheet

        return get_balance_sheet(self._session, symbol, period=period, raw=raw)

    def cash_flow(
        self,
        symbol: str,
        period: str = "quarterly",
        raw: bool = False,
    ):
        """Get a company's cash flow statement (งบกระแสเงินสด).

        Args:
            symbol: Stock symbol, e.g. ``"PTT"``.
            period: ``"quarterly"`` or ``"annual"``.
            raw: If True, return raw list of dicts instead of DataFrame.
        """
        from py_thaistock.fundamental.statements import get_cash_flow

        return get_cash_flow(self._session, symbol, period=period, raw=raw)

    def ratios(self, symbol: str, raw: bool = False):
        """Get key financial ratios for a company.

        Args:
            symbol: Stock symbol, e.g. ``"PTT"``.
            raw: If True, return raw dict instead of DataFrame.
        """
        from py_thaistock.fundamental.ratios import get_ratios

        return get_ratios(self._session, symbol, raw=raw)
