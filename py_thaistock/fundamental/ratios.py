"""Key financial ratios via Yahoo Finance."""

from __future__ import annotations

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
@cache_result(ttl=21600)  # 6h cache
def get_ratios(
    session: Session,
    symbol: str,
    raw: bool = False,
) -> pd.DataFrame | dict[str, Any]:
    """Get key financial ratios and metrics from Yahoo Finance.

    Args:
        session: The shared Session instance.
        symbol: Stock symbol, e.g. ``"PTT"``.
        raw: Return raw dict instead of DataFrame.

    Returns:
        DataFrame with ratios: trailing_pe, forward_pe, price_to_book,
        dividend_yield, beta, eps, market_cap, etc.
    """
    symbol = normalize_symbol(symbol)
    yahoo_symbol = _to_yahoo_symbol(symbol)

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

    result: dict[str, Any] = {
        "symbol": symbol,
        "market_cap": meta.get("marketCap"),
        "enterprise_value": meta.get("enterpriseValue"),
        "trailing_pe": meta.get("trailingPE"),
        "forward_pe": meta.get("forwardPE"),
        "price_to_book": meta.get("priceToBook"),
        "price_to_sales": meta.get("priceToSales"),
        "dividend_yield": meta.get("dividendYield"),
        "dividend_rate": meta.get("dividendRate"),
        "beta": meta.get("beta"),
        "eps_trailing": meta.get("epsTrailingTwelveMonths"),
        "eps_forward": meta.get("epsForward"),
        "book_value": meta.get("bookValue"),
        "revenue_per_share": meta.get("revenuePerShare"),
        "return_on_equity": meta.get("returnOnEquity"),
        "earnings_growth": meta.get("earningsGrowth"),
        "revenue_growth": meta.get("revenueGrowth"),
    }

    if raw:
        return result

    return pd.DataFrame([result]).set_index("symbol")
