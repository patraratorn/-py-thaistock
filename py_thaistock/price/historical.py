"""Historical OHLCV data from Settrade."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.core.exceptions import InvalidSymbolError
from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.http import safe_get_html
from py_thaistock.utils.parsers import parse_html, safe_float, safe_int, table_to_rows
from py_thaistock.utils.symbols import normalize_symbol

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

SETTRADE_HISTORICAL_URL = "https://www.settrade.com/C04_StockQuoteHis_p1.jsp"


@retry_on_failure(max_attempts=3)
@cache_result(ttl=3600)  # 1h for historical (today might change, but caching is fine)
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
        start: Start date ``"YYYY-MM-DD"``. Defaults to 365 days ago.
        end: End date ``"YYYY-MM-DD"``. Defaults to today.
        interval: Bar interval — ``"1d"``, ``"1w"``, ``"1m"``.
        raw: Return raw list of dicts instead of DataFrame.

    Returns:
        DataFrame with columns: date, open, high, low, close, volume, value.
    """
    symbol = normalize_symbol(symbol)

    # Default date range: last 1 year
    if end is None:
        end_date = datetime.now()
    else:
        end_date = datetime.strptime(end, "%Y-%m-%d")

    if start is None:
        start_date = end_date - timedelta(days=365)
    else:
        start_date = datetime.strptime(start, "%Y-%m-%d")

    records = _fetch_settrade_history(session, symbol, start_date, end_date)

    # Aggregate for weekly/monthly intervals
    if interval == "1w":
        records = _aggregate_weekly(records)
    elif interval == "1m":
        records = _aggregate_monthly(records)

    if raw:
        return records

    if not records:
        return pd.DataFrame(
            columns=["date", "open", "high", "low", "close", "volume", "value"]
        )

    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.set_index("date").sort_index()
    return df


def _fetch_settrade_history(
    session: Session,
    symbol: str,
    start_date: datetime,
    end_date: datetime,
) -> list[dict[str, Any]]:
    """Internal: scrape historical price table from Settrade."""
    url = (
        f"{SETTRADE_HISTORICAL_URL}?txtSymbol={symbol}"
        f"&ssoPageId=10&type=trade&sort=date&order=desc"
    )

    try:
        html = safe_get_html(session.http, url)
    except Exception as e:
        raise InvalidSymbolError(
            f"Failed to fetch historical data for {symbol}: {e}", symbol=symbol
        ) from e

    soup = parse_html(html)

    # Settrade historical data in a table
    table = soup.select_one(
        "table.table-info, #MainContent_gdvData, table.table-striped"
    )
    if table is None:
        table = soup.find("table")

    if table is None:
        return []

    rows = table_to_rows(table)
    records: list[dict[str, Any]] = []

    for row in rows:
        # Expected: Date, Open, High, Low, Close, Volume, Value
        if len(row) < 5:
            continue

        date_str = row[0]
        try:
            date_parsed = datetime.strptime(date_str, "%d/%m/%Y")
        except ValueError:
            try:
                date_parsed = datetime.strptime(date_str, "%Y-%m-%d")
            except ValueError:
                continue

        # Filter by date range
        if date_parsed < start_date or date_parsed > end_date:
            continue

        record: dict[str, Any] = {
            "date": date_parsed.strftime("%Y-%m-%d"),
            "open": safe_float(row[1]) if len(row) > 1 else None,
            "high": safe_float(row[2]) if len(row) > 2 else None,
            "low": safe_float(row[3]) if len(row) > 3 else None,
            "close": safe_float(row[4]) if len(row) > 4 else None,
            "volume": safe_int(row[5]) if len(row) > 5 else None,
            "value": safe_float(row[6]) if len(row) > 6 else None,
        }
        records.append(record)

    return records


def _aggregate_weekly(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate daily records into weekly OHLCV."""
    if not records:
        return []
    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"])
    df = df.set_index("date").sort_index()

    weekly = df.resample("W").agg(
        {
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
            "volume": "sum",
            "value": "sum",
        }
    ).dropna()

    weekly = weekly.reset_index()
    weekly["date"] = weekly["date"].dt.strftime("%Y-%m-%d")
    return weekly.to_dict("records")


def _aggregate_monthly(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate daily records into monthly OHLCV."""
    if not records:
        return []
    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"])
    df = df.set_index("date").sort_index()

    monthly = df.resample("ME").agg(
        {
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
            "volume": "sum",
            "value": "sum",
        }
    ).dropna()

    monthly = monthly.reset_index()
    monthly["date"] = monthly["date"].dt.strftime("%Y-%m-%d")
    return monthly.to_dict("records")
