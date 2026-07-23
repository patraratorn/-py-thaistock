"""Main entry point — the ThaistockClient."""

from __future__ import annotations

from typing import TYPE_CHECKING

from py_thaistock.core.session import Session

if TYPE_CHECKING:
    from py_thaistock.analyze import Analyze
    from py_thaistock.calendar import Calendar
    from py_thaistock.corporate import Corporate
    from py_thaistock.dividend import Dividend
    from py_thaistock.fundamental import Fundamental
    from py_thaistock.market import Market
    from py_thaistock.price import Price
    from py_thaistock.screener import Screener
    from py_thaistock.validate import Validator


class ThaistockClient:
    """The main entry point for py-thaistock.

    Create one instance and access sub-modules via properties::

        from py_thaistock import ThaistockClient

        client = ThaistockClient()

        # Market data
        df = client.market.listings()
        df = client.market.index("SET")

        # Price data
        df = client.price.quote("PTT")
        df = client.price.history("PTT", start="2024-01-01")

        # Fundamental data
        df = client.fundamental.profile("PTT")
        df = client.fundamental.income_statement("PTT")

        # Dividend data
        df = client.dividend.history("PTT")

        # Corporate data
        df = client.corporate.major_shareholders("PTT")

        # Screener
        df = client.screener.top_gainers(10)
        df = client.screener.near_52w_low()

        # Analysis
        result = client.analyze("PTT")
        print(result.display)  # Full report with BUY/SELL/HOLD

        # Trading calendar
        if client.calendar.is_market_open():
            print("Market is open!")

    Args:
        timeout: HTTP request timeout in seconds (default 30).
        proxy: Optional HTTP proxy URL.
        cache_dir: Optional custom cache directory. Uses system default if not set.
    """

    def __init__(
        self,
        timeout: float = 30.0,
        proxy: str | None = None,
        cache_dir: str | None = None,
    ) -> None:
        self._session = Session(
            timeout=timeout,
            proxy=proxy,
            cache_dir=cache_dir,
        )
        self._price: Price | None = None
        self._market: Market | None = None
        self._fundamental: Fundamental | None = None
        self._dividend: Dividend | None = None
        self._corporate: Corporate | None = None
        self._analyze: Analyze | None = None
        self._calendar: Calendar | None = None
        self._screener: Screener | None = None
        self._validate: Validator | None = None

    # -- Sub-module accessors (lazy-loaded) ---------------------------------

    @property
    def price(self) -> Price:
        """Access price data: quotes, historical OHLCV."""
        if self._price is None:
            from py_thaistock.price import Price

            self._price = Price(self._session)
        return self._price

    @property
    def market(self) -> Market:
        """Access market data: indices, listings, sectors, foreign flow."""
        if self._market is None:
            from py_thaistock.market import Market

            self._market = Market(self._session)
        return self._market

    @property
    def fundamental(self) -> Fundamental:
        """Access fundamental data: profiles, financial statements, ratios."""
        if self._fundamental is None:
            from py_thaistock.fundamental import Fundamental

            self._fundamental = Fundamental(self._session)
        return self._fundamental

    @property
    def dividend(self) -> Dividend:
        """Access dividend data: history, calendar, upcoming XD."""
        if self._dividend is None:
            from py_thaistock.dividend import Dividend

            self._dividend = Dividend(self._session)
        return self._dividend

    @property
    def corporate(self) -> Corporate:
        """Access corporate data: major shareholders, insider trades."""
        if self._corporate is None:
            from py_thaistock.corporate import Corporate

            self._corporate = Corporate(self._session)
        return self._corporate

    @property
    def calendar(self) -> Calendar:
        """Access SET trading calendar: holidays, market hours, status."""
        if self._calendar is None:
            from py_thaistock.calendar import Calendar

            self._calendar = Calendar(self._session)
        return self._calendar

    @property
    def screener(self) -> Screener:
        """Access built-in stock screeners."""
        if self._screener is None:
            from py_thaistock.screener import Screener

            self._screener = Screener(self._session)
        return self._screener

    @property
    def analyze(self) -> Analyze:
        """Analyze a stock — technical + fundamental = BUY/SELL/HOLD.

        Usage::

            result = client.analyze("PTT")
            print(result.display)       # Full report
            print(result.recommendation) # "BUY", "SELL", or "HOLD"
            print(result.overall_score)  # 0-100
        """
        if self._analyze is None:
            from py_thaistock.analyze import Analyze

            self._analyze = Analyze(self._session)
        return self._analyze

    @property
    def validate(self) -> Validator:
        """Cross-source data validation and trust scoring.

        Usage::

            report = client.validate.verify_price("PTT")
            print(report.trust_level)  # "high", "medium", "low", "conflict"
        """
        if self._validate is None:
            from py_thaistock.validate import Validator

            self._validate = Validator(self._session)
        return self._validate

    def compare(self, *symbols: str) -> str:
        """Compare multiple stocks side-by-side.

        Usage::

            print(client.compare("PTT", "SCC", "KBANK"))

        Returns:
            Formatted comparison string.
        """
        from py_thaistock.compare import compare as _compare

        result = _compare(self._session, list(symbols))
        return result.display

    # -- Utility methods ---------------------------------------------------

    def clear_cache(self) -> None:
        """Clear all cached data."""
        self._session.cache.clear()

    @property
    def cache_size(self) -> int:
        """Number of entries in the persistent cache."""
        return self._session.cache.size

    def close(self) -> None:
        """Close the underlying HTTP client and cache.

        Call this when you are done using the client to free resources.
        """
        self._session.close()

    def __enter__(self) -> ThaistockClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
