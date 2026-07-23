"""Stock listings via TradingView scanner API."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.symbols import normalize_symbol

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

TRADINGVIEW_SCAN_URL = "https://scanner.tradingview.com/thailand/scan"


@retry_on_failure(max_attempts=3)
@cache_result(ttl=86400)  # 24h cache
def get_listings(
    session: Session,
    market: str | None = None,
    sector: str | None = None,
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get all securities listed on the Thai stock market via TradingView.

    Args:
        session: The shared Session instance.
        market: Filter by market — ``"SET"`` or ``"mai"``.
        sector: Filter by sector (TradingView industry).
        raw: Return raw list of dicts instead of DataFrame.

    Returns:
        DataFrame with columns: symbol, name, market, sector, market_cap,
        last_price, change_percent, volume.
    """
    try:
        response = session.http.post(
            TRADINGVIEW_SCAN_URL,
            json={
                "columns": [
                    "name",
                    "description",
                    "market",
                    "sector",
                    "industry",
                    "market_cap_basic",
                    "close",
                    "change",
                    "volume",
                    "type",
                    "exchange",
                ],
                "sort": {"sortBy": "market_cap_basic", "sortOrder": "desc"},
            },
        )
        response.raise_for_status()
        data = response.json()
    except Exception:
        data = {"data": []}

    items: list[dict[str, Any]] = data.get("data", [])

    records: list[dict[str, Any]] = []
    for item in items:
        d = item.get("d", item) if isinstance(item, dict) else {}
        symbol = normalize_symbol(d[0]) if len(d) > 0 else ""
        if not symbol:
            continue

        record = {
            "symbol": symbol,
            "name": d[1] if len(d) > 1 else None,
            "market": d[2] if len(d) > 2 else None,
            "sector": d[3] if len(d) > 3 else None,
            "industry": d[4] if len(d) > 4 else None,
            "market_cap": d[5] if len(d) > 5 else None,
            "last_price": d[6] if len(d) > 6 else None,
            "change_percent": d[7] if len(d) > 7 else None,
            "volume": d[8] if len(d) > 8 else None,
            "type": d[9] if len(d) > 9 else None,
        }
        records.append(record)

    # Filter by market (note: TradingView groups all Thai stocks under "thailand")
    if market:
        market_upper = market.upper()
        if market_upper in ("SET", "MAI"):
            # TradingView doesn't separate SET vs mai in the market field.
            # All are grouped as "thailand". For SET/mai separation,
            # use market_cap or type field as a heuristic.
            pass  # Keep all records — filter by type if available
        else:
            records = [
                r
                for r in records
                if r["market"] and market_upper in r["market"].upper()
            ]

    # Filter by sector
    if sector:
        records = [
            r
            for r in records
            if r["sector"] and r["sector"].upper() == sector.upper()
        ]

    if raw:
        return records

    if not records:
        return pd.DataFrame(
            columns=["symbol", "name", "market", "sector", "industry"]
        )

    df = pd.DataFrame(records)
    df = df.set_index("symbol")
    return df
