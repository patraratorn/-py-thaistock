"""Yahoo Finance quote summary — richer fundamental data.

The chart API (v8) often returns None for PE, PBV, etc. on Thai stocks.
The quote summary endpoint (v6) provides more complete fundamental data.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import httpx

from py_thaistock.utils.decorators import cache_result, retry_on_failure

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

YAHOO_QUOTE_SUMMARY = "https://query1.finance.yahoo.com/v6/finance/quoteSummary/{symbol}"


@retry_on_failure(max_attempts=2)
@cache_result(ttl=3600)
def fetch_quote_summary(session: Session, symbol: str) -> dict[str, Any]:
    """Fetch detailed fundamental data from Yahoo Finance quote summary.

    This endpoint provides richer data than the chart API, including
    forward PE, PEG ratio, profit margins, revenue growth, etc.

    Args:
        session: Shared Session.
        symbol: Yahoo Finance symbol (e.g., "PTT.BK").

    Returns:
        Dict of fundamental metrics, empty if not available.
    """
    modules = [
        "summaryDetail",
        "defaultKeyStatistics",
        "financialData",
        "price",
    ]
    params = "modules=" + ",".join(modules)

    url = YAHOO_QUOTE_SUMMARY.format(symbol=symbol) + "?" + params

    try:
        response = session.http.get(url)
        if response.status_code != 200:
            return {}
        data = response.json()
    except (httpx.RequestError, ValueError):
        return {}

    result: dict[str, Any] = {}

    try:
        summary = (
            data.get("quoteSummary", {})
            .get("result", [{}])[0]
        )

        # summaryDetail
        detail = summary.get("summaryDetail", {})
        if detail:
            result["trailing_pe"] = _extract(detail, "trailingPE", "raw")
            result["forward_pe"] = _extract(detail, "forwardPE", "raw")
            result["price_to_book"] = _extract(detail, "priceToBook", "raw")
            result["dividend_yield"] = _extract(detail, "dividendYield", "raw")
            result["dividend_rate"] = _extract(detail, "dividendRate", "raw")
            result["market_cap"] = _extract(detail, "marketCap", "raw")
            result["beta"] = _extract(detail, "beta", "raw")

        # defaultKeyStatistics
        stats = summary.get("defaultKeyStatistics", {})
        if stats:
            result["enterprise_value"] = _extract(stats, "enterpriseValue", "raw")
            result["enterprise_to_revenue"] = _extract(stats, "enterpriseToRevenue", "raw")
            result["enterprise_to_ebitda"] = _extract(stats, "enterpriseToEbitda", "raw")
            result["profit_margins"] = _extract(stats, "profitMargins", "raw")
            result["revenue_per_share"] = _extract(stats, "revenuePerShare", "raw")
            result["book_value"] = _extract(stats, "bookValue", "raw")
            result["price_to_sales"] = _extract(stats, "priceToSales", "raw")
            result["peg_ratio"] = _extract(stats, "pegRatio", "raw")
            result["short_ratio"] = _extract(stats, "shortRatio", "raw")
            result["earnings_quarterly_growth"] = _extract(stats, "earningsQuarterlyGrowth", "raw")
            result["revenue_quarterly_growth"] = _extract(stats, "revenueQuarterlyGrowth", "raw")
            result["52_week_change"] = _extract(stats, "52WeekChange", "raw")

        # financialData
        fin = summary.get("financialData", {})
        if fin:
            result["current_price"] = _extract(fin, "currentPrice", "raw")
            result["target_mean_price"] = _extract(fin, "targetMeanPrice", "raw")
            result["target_high_price"] = _extract(fin, "targetHighPrice", "raw")
            result["target_low_price"] = _extract(fin, "targetLowPrice", "raw")
            result["recommendation_key"] = _extract(fin, "recommendationKey")
            result["number_of_analyst_opinions"] = _extract(fin, "numberOfAnalystOpinions", "raw")
            result["return_on_equity"] = _extract(fin, "returnOnEquity", "raw")
            result["return_on_assets"] = _extract(fin, "returnOnAssets", "raw")
            result["debt_to_equity"] = _extract(fin, "debtToEquity", "raw")
            result["earnings_growth"] = _extract(fin, "earningsGrowth", "raw")
            result["revenue_growth"] = _extract(fin, "revenueGrowth", "raw")

    except (KeyError, IndexError, TypeError):
        pass

    return result


def _extract(data: dict, key: str, subkey: str | None = None) -> Any | None:
    """Extract a value from nested dict {key: {subkey: value}}."""
    if key not in data:
        return None
    val = data[key]
    if isinstance(val, dict) and subkey:
        return val.get(subkey)
    if isinstance(val, dict):
        return val.get("raw")
    return val
