"""SET Index data — current values for major indices."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.http import safe_get_html, safe_get_json
from py_thaistock.utils.parsers import parse_html

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

# SET market index API
SET_INDEX_URL = "https://www.set.or.th/api/set/marketIndex"

# Index name mapping (our IDs to SET internal names)
INDEX_MAP: dict[str, str] = {
    "SET": "SET Index",
    "SET50": "SET50 Index",
    "SET100": "SET100 Index",
    "mai": "mai Index",
    "sSET": "sSET Index",
}


@retry_on_failure(max_attempts=3)
@cache_result(ttl=30)  # 30s cache — indices update frequently during trading
def get_index(
    session: Session,
    name: str = "SET",
    raw: bool = False,
) -> pd.DataFrame | dict[str, Any]:
    """Get current data for a single SET index.

    Args:
        session: The shared Session instance.
        name: Index identifier — ``"SET"``, ``"SET50"``, ``"SET100"``,
              ``"mai"``, or ``"sSET"``.
        raw: Return raw dict instead of DataFrame.
    """
    indices_data = _fetch_indices(session)
    key = INDEX_MAP.get(name.upper(), name)

    found = None
    for idx in indices_data:
        if idx.get("name", "").upper() == key.upper() or idx.get("name", "").startswith(key):
            found = idx
            break

    if found is None:
        found = {
            "name": key,
            "last": None,
            "change": None,
            "percent_change": None,
            "high": None,
            "low": None,
            "volume": None,
            "value": None,
            "timestamp": datetime.now().isoformat(),
        }

    if raw:
        return found

    return pd.DataFrame([found]).set_index("name")


@retry_on_failure(max_attempts=3)
@cache_result(ttl=30)
def get_indices(
    session: Session,
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get all major SET indices at once.

    Args:
        session: The shared Session instance.
        raw: Return raw list of dicts instead of DataFrame.
    """
    data = _fetch_indices(session)

    if raw:
        return data

    if not data:
        return pd.DataFrame()

    df = pd.DataFrame(data)
    if "name" in df.columns:
        df = df.set_index("name")
    return df


def _fetch_indices(session: Session) -> list[dict[str, Any]]:
    """Internal: fetch and parse index data from SET."""
    try:
        # Try JSON API first
        resp = safe_get_json(session.http, SET_INDEX_URL)
        items = resp if isinstance(resp, list) else resp.get("data", resp.get("index", []))
        if isinstance(items, dict):
            items = list(items.values())
        results: list[dict[str, Any]] = []
        for item in items:
            results.append(
                {
                    "name": item.get("name", item.get("indexName", "")),
                    "last": item.get("last", item.get("lastPrice", None)),
                    "change": item.get("change", item.get("changeValue", None)),
                    "percent_change": item.get("percentChange", item.get("pctChange", None)),
                    "high": item.get("high", None),
                    "low": item.get("low", None),
                    "volume": item.get("volume", None),
                    "value": item.get("value", None),
                    "timestamp": datetime.now().isoformat(),
                }
            )
        return results
    except Exception:
        pass

    # Fallback: scrape HTML (traditional SET index page)
    try:
        html = safe_get_html(session.http, "https://www.set.or.th/th/market/index")
        soup = parse_html(html)
        # Look for index data in the page
        table = soup.find("table")
        if table:
            rows = table.find_all("tr")
            results = []
            for row in rows[1:]:  # skip header
                cells = row.find_all("td")
                if len(cells) >= 5:
                    results.append(
                        {
                            "name": cells[0].get_text(strip=True),
                            "last": _parse_float(cells[1].get_text(strip=True)),
                            "change": _parse_float(cells[2].get_text(strip=True)),
                            "percent_change": _parse_float(cells[3].get_text(strip=True)),
                            "high": _parse_float(cells[4].get_text(strip=True)) if len(cells) > 4 else None,
                            "low": _parse_float(cells[5].get_text(strip=True)) if len(cells) > 5 else None,
                            "timestamp": datetime.now().isoformat(),
                        }
                    )
            return results
    except Exception:
        pass

    return []


def _parse_float(raw: str) -> float | None:
    """Parse a string to float, handling Thai formatting."""
    try:
        return float(raw.replace(",", ""))
    except (ValueError, TypeError):
        return None
