"""Market data — indices, listings, sectors, foreign flow."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from py_thaistock.core.session import Session


class Market:
    """Access Thai stock market data.

    Provides SET index data, stock listings, sector breakdowns,
    and foreign investor flow data.

    Don't instantiate directly — use :attr:`ThaistockClient.market`.
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self._cache = session.cache

    def listings(
        self,
        market: str | None = None,
        sector: str | None = None,
        raw: bool = False,
    ):
        """Get a list of all securities listed on the Thai stock market.

        Args:
            market: Filter by market — ``"SET"`` or ``"mai"``.
            sector: Filter by industry sector code, e.g. ``"ENERG"``.
            raw: If True, return raw list of dicts instead of DataFrame.
        """
        from py_thaistock.market.listings import get_listings

        return get_listings(self._session, market=market, sector=sector, raw=raw)

    def index(self, name: str = "SET", raw: bool = False):
        """Get current index data.

        Args:
            name: Index identifier — ``"SET"``, ``"SET50"``, ``"SET100"``,
                  ``"mai"``, or ``"sSET"``.
            raw: If True, return raw dict instead of DataFrame.
        """
        from py_thaistock.market.indices import get_index

        return get_index(self._session, name=name, raw=raw)

    def indices(self, raw: bool = False):
        """Get all major SET indices at once.

        Args:
            raw: If True, return raw list of dicts instead of DataFrame.
        """
        from py_thaistock.market.indices import get_indices

        return get_indices(self._session, raw=raw)

    def sectors(self, raw: bool = False):
        """Get sector/industry group performance data.

        Args:
            raw: If True, return raw list of dicts instead of DataFrame.
        """
        from py_thaistock.market.sectors import get_sectors

        return get_sectors(self._session, raw=raw)

    def foreign_flow(
        self,
        start: str | None = None,
        end: str | None = None,
        raw: bool = False,
    ):
        """Get daily foreign investor net buy/sell data.

        Args:
            start: Start date in ISO format ``"YYYY-MM-DD"``.
            end: End date in ISO format ``"YYYY-MM-DD"``.
            raw: If True, return raw list of dicts instead of DataFrame.
        """
        from py_thaistock.market.foreign import get_foreign_flow

        return get_foreign_flow(self._session, start=start, end=end, raw=raw)
