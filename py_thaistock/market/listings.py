"""Fetch and parse the list of all securities from SET."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.http import safe_get_json
from py_thaistock.utils.symbols import normalize_symbol

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

# SET API endpoint for security listings
SET_LISTINGS_URL = "https://www.set.or.th/api/set/setlist"


@retry_on_failure(max_attempts=3)
@cache_result(ttl=86400)  # 24h cache — listings rarely change
def get_listings(
    session: Session,
    market: str | None = None,
    sector: str | None = None,
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get all securities listed on SET / mai.

    Args:
        session: The shared Session instance.
        market: Filter by market — ``"SET"`` or ``"mai"``. None = both.
        sector: Filter by sector code (e.g. ``"ENERG"``). None = all.
        raw: Return raw list of dicts instead of DataFrame.

    Returns:
        DataFrame with columns: symbol, name, market, sector, industry,
        first_trade_date, market_cap, last_price.
    """
    data = safe_get_json(session.http, SET_LISTINGS_URL)
    securities: list[dict[str, Any]] = data.get("securitySymbol", data.get("data", data))

    if isinstance(securities, dict):
        securities = list(securities.values())

    if not isinstance(securities, list):
        securities = []

    # Normalize and build records
    records: list[dict[str, Any]] = []
    for item in securities:
        symbol = normalize_symbol(item.get("symbol", ""))
        if not symbol:
            continue
        record = {
            "symbol": symbol,
            "name": item.get("nameTH", item.get("name", "")),
            "name_en": item.get("nameEN", item.get("nameTH", "")),
            "market": item.get("market", "").upper(),
            "sector": item.get("sector", item.get("sectorName", "")),
            "industry": item.get("industry", item.get("industryName", "")),
            "first_trade_date": item.get("firstTradeDate", ""),
            "market_cap": item.get("marketCap", None),
            "last_price": item.get("lastPrice", item.get("last", None)),
        }
        records.append(record)

    # Apply filters
    if market:
        records = [r for r in records if r["market"].upper() == market.upper()]
    if sector:
        records = [r for r in records if r["sector"].upper() == sector.upper()]

    if raw:
        return records

    if not records:
        return pd.DataFrame(
            columns=["symbol", "name", "name_en", "market", "sector", "industry"]
        )

    df = pd.DataFrame(records)
    df = df.set_index("symbol")
    return df
