"""SET Index data via Yahoo Finance API."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.utils.decorators import cache_result, retry_on_failure

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart"

# SET indices on Yahoo Finance
INDEX_YAHOO_MAP: dict[str, str] = {
    "SET": "^SET.BK",
    "SET50": "SET50.BK",
    "SET100": "SET100.BK",
    "mai": "MAI.BK",
    "sSET": "^SSET.BK",
}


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
@cache_result(ttl=30)
def get_index(
    session: Session,
    name: str = "SET",
    raw: bool = False,
) -> pd.DataFrame | dict[str, Any]:
    """Get current data for a single SET index via Yahoo Finance.

    Args:
        session: The shared Session instance.
        name: Index identifier — ``"SET"``, ``"SET50"``, ``"SET100"``,
              ``"mai"``, or ``"sSET"``.
        raw: Return raw dict instead of DataFrame.
    """
    yahoo_symbol = INDEX_YAHOO_MAP.get(name.upper(), name)
    crumb = _get_yahoo_crumb(session)

    url = f"{YAHOO_CHART_URL}/{yahoo_symbol}?interval=1d&range=5d"
    if crumb:
        url += f"&crumb={crumb}"

    try:
        response = session.http.get(url)
        data = response.json()
    except Exception:
        data = {}

    chart = data.get("chart", {})
    results = chart.get("result", [])

    meta = results[0].get("meta", {}) if results else {}

    found: dict[str, Any] = {
        "name": name,
        "last": meta.get("regularMarketPrice"),
        "change": _safe_diff(
            meta.get("regularMarketPrice"), meta.get("chartPreviousClose")
        ),
        "percent_change": _safe_pct(
            meta.get("regularMarketPrice"), meta.get("chartPreviousClose")
        ),
        "high": meta.get("regularMarketDayHigh"),
        "low": meta.get("regularMarketDayLow"),
        "previous_close": meta.get("chartPreviousClose"),
        "fifty_two_week_high": meta.get("fiftyTwoWeekHigh"),
        "fifty_two_week_low": meta.get("fiftyTwoWeekLow"),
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
    results = []
    for name in INDEX_YAHOO_MAP:
        try:
            idx = get_index(session, name=name, raw=True)
            if isinstance(idx, dict):
                results.append(idx)
        except Exception:
            pass

    if raw:
        return results

    if not results:
        return pd.DataFrame()

    df = pd.DataFrame(results)
    if "name" in df.columns:
        df = df.set_index("name")
    return df


def _safe_diff(current: float | None, previous: float | None) -> float | None:
    if current is None or previous is None:
        return None
    return round(current - previous, 2)


def _safe_pct(current: float | None, previous: float | None) -> float | None:
    if current is None or previous is None or previous == 0:
        return None
    return round(((current - previous) / previous) * 100, 2)
