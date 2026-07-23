"""Historical OHLCV data via Yahoo Finance API."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.core.exceptions import InvalidSymbolError
from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.symbols import normalize_symbol

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart"

# Mapping from our intervals to Yahoo Finance ranges
INTERVAL_RANGE_MAP: dict[str, tuple[str, str]] = {
    "1d": ("1d", "1y"),
    "1w": ("1wk", "1y"),
    "1m": ("1mo", "5y"),
}


def _to_yahoo_symbol(symbol: str) -> str:
    symbol = normalize_symbol(symbol)
    if symbol.endswith(".BK"):
        return symbol
    return f"{symbol}.BK"


def _get_yahoo_crumb(session: Session) -> str | None:
    try:
        r = session.http.get("https://query2.finance.yahoo.com/v1/test/getcrumb")
        if r.status_code == 200 and r.text.strip():
            crumb = r.text.strip()
            if not crumb.startswith("{") and len(crumb) < 50:
                return crumb
    except Exception:
        pass
    return None


@retry_on_failure(max_attempts=3)
@cache_result(ttl=3600)
def get_history(
    session: Session,
    symbol: str,
    start: str | None = None,
    end: str | None = None,
    interval: str = "1d",
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get historical OHLCV data for a stock.

    Args:
        session: The shared Session instance.
        symbol: Stock symbol, e.g. ``"PTT"``.
        start: Start date ``"YYYY-MM-DD"``. Defaults to 1 year ago.
        end: End date ``"YYYY-MM-DD"``. Defaults to today.
        interval: Bar interval — ``"1d"``, ``"1w"``, ``"1m"``.
        raw: Return raw list of dicts instead of DataFrame.

    Returns:
        DataFrame with columns: date, open, high, low, close, volume.
    """
    symbol = normalize_symbol(symbol)
    yahoo_symbol = _to_yahoo_symbol(symbol)

    # Determine Yahoo interval and range
    yf_interval, yf_range = INTERVAL_RANGE_MAP.get(
        interval, ("1d", "1y")
    )

    crumb = _get_yahoo_crumb(session)
    url = (
        f"{YAHOO_CHART_URL}/{yahoo_symbol}"
        f"?interval={yf_interval}&range={yf_range}&includePrePost=false"
    )
    if crumb:
        url += f"&crumb={crumb}"

    try:
        response = session.http.get(url)
        if response.status_code != 200:
            raise InvalidSymbolError(
                f"Yahoo Finance returned {response.status_code} for {symbol}",
                symbol=symbol,
            )
        data = response.json()
    except Exception as e:
        raise InvalidSymbolError(
            f"Failed to fetch history for {symbol}: {e}", symbol=symbol
        ) from e

    chart = data.get("chart", {})
    results = chart.get("result", [])

    if not results:
        raise InvalidSymbolError(f"No data for {symbol}", symbol=symbol)

    result = results[0]
    if result.get("meta", {}).get("invalid"):
        raise InvalidSymbolError(f"Symbol not found: {symbol}", symbol=symbol)

    timestamps = result.get("timestamp", [])
    quotes = result.get("indicators", {}).get("quote", [{}])[0]

    opens = quotes.get("open", [])
    highs = quotes.get("high", [])
    lows = quotes.get("low", [])
    closes = quotes.get("close", [])
    volumes = quotes.get("volume", [])

    records: list[dict[str, Any]] = []
    for i, ts in enumerate(timestamps):
        date_str = datetime.fromtimestamp(ts).strftime("%Y-%m-%d")

        # Filter by date range
        if start and date_str < start:
            continue
        if end and date_str > end:
            continue

        records.append(
            {
                "date": date_str,
                "open": opens[i] if i < len(opens) else None,
                "high": highs[i] if i < len(highs) else None,
                "low": lows[i] if i < len(lows) else None,
                "close": closes[i] if i < len(closes) else None,
                "volume": int(volumes[i]) if i < len(volumes) and volumes[i] else None,
            }
        )

    if raw:
        return records

    if not records:
        return pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume"])

    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.set_index("date").sort_index()
    return df
