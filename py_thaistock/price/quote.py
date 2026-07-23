"""Real-time (delayed) stock quotes via Yahoo Finance API."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

import httpx
import pandas as pd

from py_thaistock.core.exceptions import InvalidSymbolError
from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.symbols import normalize_symbol, normalize_symbols

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart"


def _to_yahoo_symbol(symbol: str) -> str:
    """Convert a Thai stock symbol to Yahoo Finance format.

    PTT → PTT.BK, PTT-F → PTT-F.BK
    """
    symbol = normalize_symbol(symbol)
    if symbol.endswith(".BK"):
        return symbol
    return f"{symbol}.BK"


def _get_yahoo_crumb(session: Session) -> str | None:
    """Get a Yahoo Finance crumb (sometimes needed)."""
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
@cache_result(ttl=30)  # 30s cache — quotes update frequently
def get_quote(
    session: Session,
    symbol: str,
    raw: bool = False,
) -> pd.DataFrame | dict[str, Any]:
    """Get a real-time (delayed) quote for a single stock.

    Uses Yahoo Finance with ``.BK`` suffix for Thai stocks.

    Args:
        session: The shared Session instance.
        symbol: Stock symbol, e.g. ``"PTT"``.
        raw: Return raw dict instead of DataFrame.

    Returns:
        DataFrame with columns: symbol, last, open, high, low,
        volume, change, percent_change, previous_close, currency, time.
    """
    symbol = normalize_symbol(symbol)
    result = _fetch_yahoo_quote(session, symbol)

    if raw:
        return result

    return pd.DataFrame([result]).set_index("symbol")


def get_quotes(
    session: Session,
    symbols: list[str],
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get quotes for multiple stocks at once.

    Args:
        session: The shared Session instance.
        symbols: List of stock symbols.
        raw: Return raw list of dicts instead of DataFrame.
    """
    symbols = normalize_symbols(symbols)
    results = []
    for s in symbols:
        try:
            results.append(_fetch_yahoo_quote(session, s))
        except Exception:
            # One failed symbol doesn't kill the batch
            results.append({"symbol": s, "error": "Failed to fetch", "last": None})

    if raw:
        return results

    if not results:
        return pd.DataFrame()

    df = pd.DataFrame(results)
    if "symbol" in df.columns:
        df = df.set_index("symbol")
    return df


def _fetch_yahoo_quote(session: Session, symbol: str) -> dict[str, Any]:
    """Internal: fetch quote from Yahoo Finance."""
    yahoo_symbol = _to_yahoo_symbol(symbol)
    crumb = _get_yahoo_crumb(session)

    url = f"{YAHOO_CHART_URL}/{yahoo_symbol}?interval=1d&range=5d"
    if crumb:
        url += f"&crumb={crumb}"

    try:
        response = session.http.get(url)
        if response.status_code == 404:
            msg = _build_not_found_message(symbol)
            raise InvalidSymbolError(msg, symbol=symbol)
        if response.status_code != 200:
            raise InvalidSymbolError(
                f"Yahoo Finance returned HTTP {response.status_code} for {symbol}. "
                f"The symbol may be temporarily unavailable.",
                symbol=symbol,
            )
        data = response.json()
    except InvalidSymbolError:
        raise
    except httpx.RequestError as e:
        raise InvalidSymbolError(
            f"Network error fetching {symbol}: {e}", symbol=symbol
        ) from e

    chart = data.get("chart", {})
    results = chart.get("result", [])

    if not results or not results[0].get("meta"):
        msg = _build_not_found_message(symbol)
        raise InvalidSymbolError(msg, symbol=symbol)

    meta = results[0].get("meta", {})

    # Detect invalid symbol
    if meta.get("invalid") is True:
        raise InvalidSymbolError(
            f"Symbol not found: {symbol}", symbol=symbol
        )

    result: dict[str, Any] = {
        "symbol": symbol,
        "last": meta.get("regularMarketPrice"),
        "open": meta.get("regularMarketOpen"),
        "high": meta.get("regularMarketDayHigh"),
        "low": meta.get("regularMarketDayLow"),
        "volume": meta.get("regularMarketVolume"),
        "previous_close": meta.get("chartPreviousClose"),
        "change": _safe_diff(meta.get("regularMarketPrice"), meta.get("chartPreviousClose")),
        "percent_change": _safe_pct_change(
            meta.get("regularMarketPrice"), meta.get("chartPreviousClose")
        ),
        "currency": meta.get("currency"),
        "exchange": meta.get("exchangeName"),
        "market_cap": meta.get("marketCap"),
        "fifty_two_week_high": meta.get("fiftyTwoWeekHigh"),
        "fifty_two_week_low": meta.get("fiftyTwoWeekLow"),
        "time": datetime.now().isoformat(),
    }

    return result


def _safe_diff(current: float | None, previous: float | None) -> float | None:
    """Calculate absolute change."""
    if current is None or previous is None:
        return None
    return round(current - previous, 2)


def _safe_pct_change(current: float | None, previous: float | None) -> float | None:
    """Calculate percent change."""
    if current is None or previous is None or previous == 0:
        return None
    return round(((current - previous) / previous) * 100, 2)


def _build_not_found_message(symbol: str) -> str:
    """Build a helpful error message for a symbol that wasn't found."""
    from py_thaistock.utils.symbols import get_symbol_info, is_mai_stock

    info = get_symbol_info(symbol)
    parts = [f"Symbol not found: {symbol}"]

    if info:
        parts.append(f"  Info: {info}")
    elif is_mai_stock(symbol):
        parts.append(
            f"  Note: {symbol} is a mai-listed stock. "
            "mai stocks have limited coverage on Yahoo Finance. "
            "Consider checking SET's website directly."
        )
    else:
        # Try common suggestions
        if "-F" in symbol:
            parts.append("  Note: -F suffix = preferred share (หุ้นบุริมสิทธิ). Try the base symbol.")
        elif "-R" in symbol:
            parts.append("  Note: -R suffix = NVDR. Try the base symbol without -R.")

    parts.append(
        "  Possible reasons: delisted, merged, suspended, or not listed on Yahoo Finance."
    )
    return "\n".join(parts)
