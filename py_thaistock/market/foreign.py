"""Foreign investor flow data."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.http import safe_get_html
from py_thaistock.utils.parsers import parse_html, table_to_rows

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

SET_FOREIGN_URL = "https://www.set.or.th/th/market/foreign-investor"


@retry_on_failure(max_attempts=3)
@cache_result(ttl=1800)  # 30 min — daily data
def get_foreign_flow(
    session: Session,
    start: str | None = None,
    end: str | None = None,
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get daily foreign investor net buy/sell data.

    Args:
        session: The shared Session instance.
        start: Start date ``"YYYY-MM-DD"``. Defaults to 30 days ago.
        end: End date ``"YYYY-MM-DD"``. Defaults to today.
        raw: Return raw list of dicts instead of DataFrame.

    Returns:
        DataFrame with columns: date, net_buy_sell, buy, sell, cumulative.
    """
    records: list[dict[str, Any]] = []

    try:
        html = safe_get_html(session.http, SET_FOREIGN_URL)
        soup = parse_html(html)
        table = soup.find("table")
        if table:
            rows = table_to_rows(table)
            for row in rows[1:]:
                if len(row) >= 4:
                    records.append(
                        {
                            "date": row[0],
                            "net_buy_sell": _safe_float(row[1]),
                            "buy": _safe_float(row[2]),
                            "sell": _safe_float(row[3]),
                            "cumulative": _safe_float(row[4]) if len(row) > 4 else None,
                        }
                    )
    except Exception:
        pass

    # Filter by date range
    if start:
        records = [r for r in records if r["date"] >= start]
    if end:
        records = [r for r in records if r["date"] <= end]

    if raw:
        return records

    if not records:
        return pd.DataFrame(
            columns=["date", "net_buy_sell", "buy", "sell", "cumulative"]
        )

    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.set_index("date").sort_index()
    return df


def _safe_float(raw: str) -> float | None:
    try:
        return float(raw.replace(",", ""))
    except (ValueError, TypeError):
        return None
