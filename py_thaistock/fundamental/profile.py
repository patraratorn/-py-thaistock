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

    # Fetch richer data from quote summary API (PE, PBV, div yield, analyst targets)
    from py_thaistock.fundamental.summary import fetch_quote_summary

    summary = fetch_quote_summary(session, yahoo_symbol)

    # Merge: start with chart API, overlay summary (prefer summary for fundamentals)
    result: dict[str, Any] = {
        "symbol": symbol,
        "name": meta.get("shortName") or meta.get("longName"),
        "exchange": meta.get("exchangeName"),
        "currency": meta.get("currency"),
        # Market price data (from chart API — most reliable)
        "market_cap": summary.get("market_cap") or meta.get("marketCap"),
        "trailing_pe": summary.get("trailing_pe") or meta.get("trailingPE"),
        "forward_pe": summary.get("forward_pe") or meta.get("forwardPE"),
        "peg_ratio": summary.get("peg_ratio"),
        "eps_trailing_twelve_months": meta.get("epsTrailingTwelveMonths"),
        "eps_forward": meta.get("epsForward"),
        "dividend_yield": summary.get("dividend_yield") or meta.get("dividendYield"),
        "dividend_rate": summary.get("dividend_rate") or meta.get("dividendRate"),
        "beta": summary.get("beta") or meta.get("beta"),
        "price_to_book": summary.get("price_to_book") or meta.get("priceToBook"),
        "price_to_sales": summary.get("price_to_sales"),
        "book_value": summary.get("book_value") or meta.get("bookValue"),
        "enterprise_value": summary.get("enterprise_value"),
        "return_on_equity": summary.get("return_on_equity"),
        "return_on_assets": summary.get("return_on_assets"),
        "debt_to_equity": summary.get("debt_to_equity"),
        "profit_margins": summary.get("profit_margins"),
        "revenue_growth": summary.get("revenue_growth"),
        "earnings_growth": summary.get("earnings_growth"),
        "earnings_quarterly_growth": summary.get("earnings_quarterly_growth"),
        # Price ranges
        "fifty_two_week_high": meta.get("fiftyTwoWeekHigh"),
        "fifty_two_week_low": meta.get("fiftyTwoWeekLow"),
        "fifty_day_average": meta.get("fiftyDayAverage"),
        "two_hundred_day_average": meta.get("twoHundredDayAverage"),
        "52_week_change": summary.get("52_week_change"),
        # Shares
        "shares_outstanding": meta.get("sharesOutstanding"),
        # Analyst targets
        "analyst_target_mean": summary.get("target_mean_price"),
        "analyst_target_high": summary.get("target_high_price"),
        "analyst_target_low": summary.get("target_low_price"),
        "analyst_recommendation": summary.get("recommendation_key"),
        "analyst_count": summary.get("number_of_analyst_opinions"),
        # Current trading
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
