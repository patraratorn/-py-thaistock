"""Dividend history, upcoming XD dates, and calendar."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.core.exceptions import InvalidSymbolError
from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.http import safe_get_html
from py_thaistock.utils.parsers import parse_html, safe_float, table_to_rows
from py_thaistock.utils.symbols import normalize_symbol

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

SETTRADE_DIVIDEND_URL = "https://www.settrade.com/C05_StockDividend_p1.jsp"
SET_DIVIDEND_URL = "https://www.set.or.th/th/market/product/stock/quote/{symbol}/dividend"


@retry_on_failure(max_attempts=3)
@cache_result(ttl=21600)  # 6h
def get_dividend_history(
    session: Session,
    symbol: str,
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get dividend payment history for a stock.

    Args:
        session: The shared Session instance.
        symbol: Stock symbol.
        raw: Return raw list of dicts instead of DataFrame.
    """
    symbol = normalize_symbol(symbol)
    records = _fetch_dividend_table(session, symbol)

    if raw:
        return records

    if not records:
        return pd.DataFrame(
            columns=["symbol", "xd_date", "payment_date", "dividend_per_share",
                     "dividend_type", "operation_period"]
        )

    df = pd.DataFrame(records)
    df["xd_date"] = pd.to_datetime(df["xd_date"], errors="coerce")
    df["payment_date"] = pd.to_datetime(df["payment_date"], errors="coerce")
    return df


@retry_on_failure(max_attempts=3)
@cache_result(ttl=1800)  # 30 min
def get_upcoming_dividends(
    session: Session,
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get upcoming XD dates across the market.

    Args:
        session: The shared Session instance.
        raw: Return raw list of dicts instead of DataFrame.
    """
    records: list[dict[str, Any]] = []

    try:
        html = safe_get_html(session.http, "https://www.set.or.th/th/market/info/dividend")
        soup = parse_html(html)
        table = soup.find("table")
        if table:
            rows = table_to_rows(table)
            for row in rows[1:]:
                if len(row) >= 5:
                    records.append(
                        {
                            "symbol": row[0],
                            "xd_date": row[1],
                            "payment_date": row[2] if len(row) > 2 else None,
                            "dividend_per_share": safe_float(row[3]) if len(row) > 3 else None,
                            "dividend_type": row[4] if len(row) > 4 else None,
                        }
                    )
    except Exception:
        pass

    if raw:
        return records

    if not records:
        return pd.DataFrame()

    df = pd.DataFrame(records)
    df["xd_date"] = pd.to_datetime(df["xd_date"], errors="coerce")
    return df


@retry_on_failure(max_attempts=3)
@cache_result(ttl=21600)
def get_dividend_calendar(
    session: Session,
    year: int | None = None,
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get full dividend calendar for a year.

    Args:
        session: The shared Session instance.
        year: Calendar year (defaults to current).
        raw: Return raw list of dicts instead of DataFrame.
    """
    if year is None:
        year = datetime.now().year

    all_records: list[dict[str, Any]] = []

    try:
        url = f"https://www.set.or.th/th/market/info/dividend?year={year}"
        html = safe_get_html(session.http, url)
        soup = parse_html(html)
        table = soup.find("table")
        if table:
            rows = table_to_rows(table)
            for row in rows[1:]:
                if len(row) >= 6:
                    all_records.append(
                        {
                            "symbol": row[0] if len(row) > 0 else None,
                            "name": row[1] if len(row) > 1 else None,
                            "xd_date": row[2] if len(row) > 2 else None,
                            "payment_date": row[3] if len(row) > 3 else None,
                            "dividend_per_share": safe_float(row[4]) if len(row) > 4 else None,
                            "dividend_type": row[5] if len(row) > 5 else None,
                        }
                    )
    except Exception:
        pass

    if raw:
        return all_records

    if not all_records:
        return pd.DataFrame()

    df = pd.DataFrame(all_records)
    return df


def _fetch_dividend_table(
    session: Session, symbol: str
) -> list[dict[str, Any]]:
    """Internal: fetch dividend data from Settrade or SET."""
    records: list[dict[str, Any]] = []

    # Try Settrade first
    try:
        url = f"{SETTRADE_DIVIDEND_URL}?txtSymbol={symbol}"
        html = safe_get_html(session.http, url)
        soup = parse_html(html)

        if "ไม่พบหลักทรัพย์" in html:
            raise InvalidSymbolError(f"Symbol not found: {symbol}", symbol=symbol)

        table = soup.find("table")
        if table:
            rows = table_to_rows(table)
            for row in rows[1:]:
                if len(row) >= 4:
                    records.append(
                        {
                            "symbol": symbol,
                            "xd_date": row[0] if len(row) > 0 else None,
                            "payment_date": row[1] if len(row) > 1 else None,
                            "dividend_per_share": safe_float(row[2]) if len(row) > 2 else None,
                            "dividend_type": row[3] if len(row) > 3 else None,
                            "operation_period": row[4] if len(row) > 4 else None,
                        }
                    )
    except InvalidSymbolError:
        raise
    except Exception:
        pass

    return records
