"""Major shareholders data from SET."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.core.exceptions import InvalidSymbolError
from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.http import safe_get_html
from py_thaistock.utils.parsers import parse_html, safe_float, table_to_rows
from py_thaistock.utils.symbols import normalize_symbol

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

SET_MAJOR_URL = "https://www.set.or.th/th/market/product/stock/quote/{symbol}/major"


@retry_on_failure(max_attempts=3)
@cache_result(ttl=86400)  # 24h — shareholder data changes infrequently
def get_major_shareholders(
    session: Session,
    symbol: str,
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get the top major shareholders for a company.

    Args:
        session: The shared Session instance.
        symbol: Stock symbol, e.g. ``"PTT"``.
        raw: Return raw list of dicts instead of DataFrame.

    Returns:
        DataFrame with columns: symbol, rank, shareholder_name, shares, percent,
        change_date.
    """
    symbol = normalize_symbol(symbol)
    url = SET_MAJOR_URL.format(symbol=symbol)
    records: list[dict[str, Any]] = []

    try:
        html = safe_get_html(session.http, url)
    except Exception as e:
        raise InvalidSymbolError(
            f"Failed to fetch shareholder data for {symbol}: {e}", symbol=symbol
        ) from e

    soup = parse_html(html)

    # Look for shareholder table
    tables = soup.find_all("table")
    target_table = None
    for table in tables:
        header_text = table.get_text().lower()
        if any(
            kw in header_text
            for kw in ["ผู้ถือหุ้น", "shareholder", "major", "รายชื่อ"]
        ):
            target_table = table
            break

    if target_table is None and tables:
        # Use the largest table on the page
        tables_sorted = sorted(tables, key=lambda t: len(t.find_all("tr")), reverse=True)
        target_table = tables_sorted[0] if tables_sorted else None

    if target_table:
        rows = table_to_rows(target_table)
        for row in rows:
            if len(row) >= 3:
                records.append(
                    {
                        "symbol": symbol,
                        "rank": _safe_int(row[0]) if len(row) > 0 else None,
                        "shareholder_name": row[1] if len(row) > 1 else None,
                        "shares": safe_float(row[2]) if len(row) > 2 else None,
                        "percent": _safe_percent(row[3]) if len(row) > 3 else None,
                        "change_date": row[4] if len(row) > 4 else None,
                    }
                )

    if raw:
        return records

    if not records:
        return pd.DataFrame(
            columns=["symbol", "rank", "shareholder_name", "shares", "percent"]
        )

    return pd.DataFrame(records)


def _safe_int(raw: str) -> int | None:
    try:
        return int(raw.replace(",", ""))
    except (ValueError, TypeError):
        return None


def _safe_percent(raw: str) -> float | None:
    try:
        return float(raw.replace(",", "").replace("%", ""))
    except (ValueError, TypeError):
        return None
