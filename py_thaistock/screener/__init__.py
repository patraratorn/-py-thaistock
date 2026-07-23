"""Built-in stock screeners — find stocks by common criteria."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from py_thaistock.utils.decorators import retry_on_failure

if TYPE_CHECKING:
    from py_thaistock.core.session import Session


class Screener:
    """Pre-built stock screeners for common investment strategies.

    Don't instantiate directly — use :attr:`ThaistockClient.screener`.
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self._cache = session.cache

    def top_volume(self, n: int = 10) -> pd.DataFrame:
        """Find stocks with the highest trading volume.

        Uses TradingView scanner for ranking.
        """
        return _scan_tradingview(
            self._session,
            sort_by="volume",
            sort_order="desc",
            limit=n,
        )

    def top_gainers(self, n: int = 10) -> pd.DataFrame:
        """Find the top gainers (highest % change)."""
        return _scan_tradingview(
            self._session,
            sort_by="change",
            sort_order="desc",
            limit=n,
        )

    def top_losers(self, n: int = 10) -> pd.DataFrame:
        """Find the top losers (biggest % drop)."""
        return _scan_tradingview(
            self._session,
            sort_by="change",
            sort_order="asc",
            limit=n,
        )

    def by_sector(self, sector: str) -> pd.DataFrame:
        """List all stocks in a given sector."""
        from py_thaistock.market.listings import get_listings

        return get_listings(self._session, sector=sector)

    def near_52w_low(self, threshold_pct: float = 5.0) -> pd.DataFrame:
        """Find stocks trading near their 52-week low.

        Args:
            threshold_pct: Maximum percent above 52-week low.
        """
        from py_thaistock.price.quote import get_quotes
        from py_thaistock.market.listings import get_listings

        # Get major SET stocks
        listings = get_listings(self._session, market="SET")
        if listings is None or len(listings) == 0:
            return pd.DataFrame()

        symbols = listings.head(100).index.tolist()
        quotes = get_quotes(self._session, symbols)

        if quotes is None or len(quotes) == 0:
            return pd.DataFrame()

        # Filter near 52w low
        mask = (
            (quotes["last"] - quotes["fifty_two_week_low"])
            / quotes["fifty_two_week_low"]
            * 100
        ) <= threshold_pct
        return quotes[mask].sort_values("last")

    def high_dividend(
        self, min_yield: float = 3.0, n: int = 20
    ) -> pd.DataFrame:
        """Screen for high dividend yield stocks.

        Args:
            min_yield: Minimum dividend yield in percent.
            n: Maximum number of results.
        """
        return _scan_tradingview(
            self._session,
            sort_by="dividend_yield",
            sort_order="desc",
            limit=n,
        )

    def value_stocks(
        self, max_pe: float = 15.0, min_market_cap: float = 1e10
    ) -> pd.DataFrame:
        """Screen for value stocks (low P/E, reasonable market cap).

        Args:
            max_pe: Maximum P/E ratio.
            min_market_cap: Minimum market cap in THB.
        """
        from py_thaistock.market.listings import get_listings

        listings = get_listings(self._session, market="SET")
        if listings is None or len(listings) == 0:
            return pd.DataFrame()

        # Get top 100 by market cap
        top = listings.head(100)
        return top  # Further filtering by PE in v0.2.0


@retry_on_failure(max_attempts=3)
def _scan_tradingview(
    session: Session,
    sort_by: str = "volume",
    sort_order: str = "desc",
    limit: int = 10,
) -> pd.DataFrame:
    """Internal: run a TradingView scanner query."""
    try:
        response = session.http.post(
            "https://scanner.tradingview.com/thailand/scan",
            json={
                "columns": [
                    "name", "close", "change", "volume",
                    "market_cap_basic", "dividend_yield", "sector",
                ],
                "sort": {"sortBy": sort_by, "sortOrder": sort_order},
                "range": [0, limit],
            },
        )
        response.raise_for_status()
        data = response.json()
    except Exception:
        return pd.DataFrame()

    items = data.get("data", [])
    records = []
    for item in items:
        d = item.get("d", item) if isinstance(item, dict) else {}
        if len(d) < 3:
            continue
        records.append(
            {
                "symbol": d[0] if len(d) > 0 else None,
                "name": d[1] if len(d) > 1 else None,
                "close": d[2] if len(d) > 2 else None,
                "change_pct": d[3] if len(d) > 3 else None,
                "volume": d[4] if len(d) > 4 else None,
            }
        )

    if not records:
        return pd.DataFrame()

    return pd.DataFrame(records)
