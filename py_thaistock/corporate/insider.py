"""Insider trading (แบบ 59-2) reports from SEC Thailand."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.http import safe_get_html
from py_thaistock.utils.parsers import parse_html, safe_float, safe_int, table_to_rows
from py_thaistock.utils.symbols import normalize_symbol

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

# SEC Thailand insider trading page
SEC_INSIDER_URL = "https://market.sec.or.th/public/idisc/th/Report"


@retry_on_failure(max_attempts=3)
@cache_result(ttl=43200)  # 12h cache
def get_insider_trades(
    session: Session,
    symbol: str | None = None,
    start: str | None = None,
    end: str | None = None,
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get insider trading (แบบ 59-2) reports from SEC.

    Args:
        session: The shared Session instance.
        symbol: Optional stock symbol to filter by.
        start: Start date ``"YYYY-MM-DD"``. Defaults to 90 days ago.
        end: End date ``"YYYY-MM-DD"``. Defaults to today.
        raw: Return raw list of dicts instead of DataFrame.

    Returns:
        DataFrame with columns: symbol, date, reporter_name, position,
        transaction_type, shares, price, value.
    """
    if symbol:
        symbol = normalize_symbol(symbol)

    # Default: last 90 days
    if end is None:
        end_date = datetime.now()
    else:
        end_date = datetime.strptime(end, "%Y-%m-%d")

    if start is None:
        start_date = end_date - timedelta(days=90)
    else:
        start_date = datetime.strptime(start, "%Y-%m-%d")

    records: list[dict[str, Any]] = []

    try:
        html = safe_get_html(session.http, SEC_INSIDER_URL)
        soup = parse_html(html)

        tables = soup.find_all("table")
        for table in tables:
            rows = table_to_rows(table)
            for row in rows:
                if len(row) < 6:
                    continue
                # Expected: Date, Symbol, Reporter, Position, Type, Shares, Price, Value
                record = {
                    "date": row[0] if len(row) > 0 else None,
                    "symbol": row[1] if len(row) > 1 else None,
                    "reporter_name": row[2] if len(row) > 2 else None,
                    "position": row[3] if len(row) > 3 else None,
                    "transaction_type": row[4] if len(row) > 4 else None,
                    "shares": safe_int(row[5]) if len(row) > 5 else None,
                    "price": safe_float(row[6]) if len(row) > 6 else None,
                    "value": safe_float(row[7]) if len(row) > 7 else None,
                }

                # Filter by symbol
                if symbol and record["symbol"]:
                    if normalize_symbol(record["symbol"]) != symbol:
                        continue

                # Filter by date range
                if record["date"]:
                    try:
                        record_date = datetime.strptime(record["date"], "%d/%m/%Y")
                    except ValueError:
                        try:
                            record_date = datetime.strptime(record["date"], "%Y-%m-%d")
                        except ValueError:
                            continue

                    if record_date < start_date or record_date > end_date:
                        continue

                records.append(record)
    except Exception:
        pass

    if raw:
        return records

    if not records:
        return pd.DataFrame(
            columns=[
                "date", "symbol", "reporter_name", "position",
                "transaction_type", "shares", "price", "value",
            ]
        )

    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.set_index("date").sort_index()
    return df
