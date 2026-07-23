"""Company profile and key statistics via Yahoo Finance."""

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
@cache_result(ttl=3600)  # 1h cache
def get_profile(
    session: Session,
    symbol: str,
    raw: bool = False,
) -> pd.DataFrame | dict[str, Any]:
    """Get a company's profile and key statistics from Yahoo Finance.

    Args:
        session: The shared Session instance.
        symbol: Stock symbol, e.g. ``"PTT"``.
        raw: Return raw dict instead of DataFrame.

    Returns:
        DataFrame with keys: symbol, name, exchange, currency, market_cap,
        pe_ratio, eps, dividend_yield, beta, fifty_two_week_high,
        fifty_two_week_low, fifty_day_avg, two_hundred_day_avg,
        shares_outstanding, book_value.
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

    # Also fetch quote summary for additional stats
    result: dict[str, Any] = {
        "symbol": symbol,
        "name": meta.get("shortName") or meta.get("longName"),
        "exchange": meta.get("exchangeName"),
        "currency": meta.get("currency"),
        "market_cap": meta.get("marketCap"),
        "trailing_pe": meta.get("trailingPE"),
        "forward_pe": meta.get("forwardPE"),
        "eps_trailing_twelve_months": meta.get("epsTrailingTwelveMonths"),
        "eps_forward": meta.get("epsForward"),
        "dividend_yield": meta.get("dividendYield"),
        "dividend_rate": meta.get("dividendRate"),
        "beta": meta.get("beta"),
        "fifty_two_week_high": meta.get("fiftyTwoWeekHigh"),
        "fifty_two_week_low": meta.get("fiftyTwoWeekLow"),
        "fifty_day_average": meta.get("fiftyDayAverage"),
        "two_hundred_day_average": meta.get("twoHundredDayAverage"),
        "shares_outstanding": meta.get("sharesOutstanding"),
        "book_value": meta.get("bookValue"),
        "price_to_book": meta.get("priceToBook"),
        "regular_market_price": meta.get("regularMarketPrice"),
        "regular_market_previous_close": meta.get("chartPreviousClose"),
        "regular_market_open": meta.get("regularMarketOpen"),
        "regular_market_day_high": meta.get("regularMarketDayHigh"),
        "regular_market_day_low": meta.get("regularMarketDayLow"),
        "regular_market_volume": meta.get("regularMarketVolume"),
    }

    if raw:
        return result

    return pd.DataFrame([result]).set_index("symbol")
