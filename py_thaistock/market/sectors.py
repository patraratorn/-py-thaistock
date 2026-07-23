"""Industry sector performance data."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.http import safe_get_html
from py_thaistock.utils.parsers import parse_html, table_to_rows

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

SET_SECTOR_URL = "https://www.set.or.th/th/market/index/sector"


@retry_on_failure(max_attempts=3)
@cache_result(ttl=60)  # 1 min cache
def get_sectors(
    session: Session,
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get industry sector performance data.

    Args:
        session: The shared Session instance.
        raw: Return raw list of dicts instead of DataFrame.

    Returns:
        DataFrame with sector name, last, change, percent_change.
    """
    records: list[dict[str, Any]] = []

    try:
        html = safe_get_html(session.http, SET_SECTOR_URL)
        soup = parse_html(html)
        table = soup.find("table")
        if table:
            rows = table_to_rows(table)
            # Expected columns: Sector, Last, Change, %Change
            for row in rows[1:]:  # skip header
                if len(row) >= 4:
                    records.append(
                        {
                            "sector": row[0],
                            "last": _safe_float(row[1]),
                            "change": _safe_float(row[2]),
                            "percent_change": _safe_float(row[3]),
                        }
                    )
    except Exception:
        pass

    if raw:
        return records

    if not records:
        return pd.DataFrame(columns=["sector", "last", "change", "percent_change"])

    df = pd.DataFrame(records)
    df = df.set_index("sector")
    return df


def _safe_float(raw: str) -> float | None:
    try:
        return float(raw.replace(",", "").replace("%", ""))
    except (ValueError, TypeError):
        return None
