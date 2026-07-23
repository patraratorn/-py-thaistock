"""Dividend data via Yahoo Finance.

Note: Full historical dividend data requires scraping SET/Settrade websites
which have bot protection. This module provides what Yahoo Finance offers
(dividend rate, yield, ex-dividend date, payout date from events data).

Full dividend history scraping will be added in v0.2.0.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.symbols import normalize_symbol

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart"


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
@cache_result(ttl=21600)  # 6h
def get_dividend_history(
    session: Session,
    symbol: str,
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get dividend information from Yahoo Finance.

    Note: Full historical data requires scraping. This endpoint returns
    current dividend rate, yield, and recent dividend events if available.

    Args:
        session: The shared Session instance.
        symbol: Stock symbol.
        raw: Return raw list of dicts instead of DataFrame.
    """
    symbol = normalize_symbol(symbol)
    yahoo_symbol = _to_yahoo_symbol(symbol)

    crumb = _get_yahoo_crumb(session)
    url = f"{YAHOO_CHART_URL}/{yahoo_symbol}?interval=1d&range=1y&events=div"
    if crumb:
        url += f"&crumb={crumb}"

    try:
        response = session.http.get(url)
        data = response.json()
    except Exception:
        data = {}

    chart = data.get("chart", {})
    results = chart.get("result", [])

    records: list[dict[str, Any]] = []

    if results:
        meta = results[0].get("meta", {})
        # Dividend events if available
        events = results[0].get("events", {}).get("dividends", {})

        for event_id, event in events.items():
            ts = event.get("date", 0)
            date_str = datetime.fromtimestamp(ts).strftime("%Y-%m-%d") if ts else None

            records.append(
                {
                    "symbol": symbol,
                    "date": date_str,
                    "amount": event.get("amount"),
                    "dividend_type": "cash",
                }
            )

        # If no events, add summary from meta
        if not records:
            div_rate = meta.get("dividendRate")
            div_yield = meta.get("dividendYield")
            if div_rate or div_yield:
                records.append(
                    {
                        "symbol": symbol,
                        "date": None,
                        "amount": div_rate,
                        "yield": div_yield,
                        "dividend_type": "annual_summary",
                    }
                )

    if raw:
        return records

    if not records:
        return pd.DataFrame(
            columns=["symbol", "date", "amount", "dividend_type"]
        )

    df = pd.DataFrame(records)
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
    return df


@retry_on_failure(max_attempts=3)
@cache_result(ttl=1800)
def get_upcoming_dividends(
    session: Session,
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get upcoming dividend events (coming in v0.2.0).

    Currently returns an empty DataFrame. Full support requires
    SET/Settrade scraping.

    Args:
        session: The shared Session instance.
        raw: Return raw list of dicts instead of DataFrame.
    """
    # TODO: Implement SET dividend calendar scraping
    if raw:
        return []
    return pd.DataFrame()


@retry_on_failure(max_attempts=3)
@cache_result(ttl=21600)
def get_dividend_calendar(
    session: Session,
    year: int | None = None,
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get dividend calendar (coming in v0.2.0).

    Currently returns an empty DataFrame. Full support requires
    SET/Settrade scraping.

    Args:
        session: The shared Session instance.
        year: Calendar year (defaults to current).
        raw: Return raw list of dicts instead of DataFrame.
    """
    # TODO: Implement SET dividend calendar scraping
    if raw:
        return []
    return pd.DataFrame()
