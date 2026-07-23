"""Real-time (delayed) stock quotes from Settrade."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.core.exceptions import InvalidSymbolError
from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.http import safe_get_html
from py_thaistock.utils.parsers import clean_number, parse_html, safe_float, safe_int
from py_thaistock.utils.symbols import normalize_symbol, normalize_symbols

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

SETTRADE_QUOTE_URL = "https://www.settrade.com/C04_StockQuote_p1.jsp"


@retry_on_failure(max_attempts=3)
@cache_result(ttl=30)  # 30s — delayed quotes update every 15-30s
def get_quote(
    session: Session,
    symbol: str,
    raw: bool = False,
) -> pd.DataFrame | dict[str, Any]:
    """Get a real-time (15-min delayed) quote for a single stock.

    Args:
        session: The shared Session instance.
        symbol: Stock symbol, e.g. ``"PTT"``.
        raw: Return raw dict instead of DataFrame.

    Returns:
        DataFrame with columns: symbol, last, bid, offer, open, high, low,
        volume, value, change, percent_change, time.
    """
    symbol = normalize_symbol(symbol)
    result = _fetch_settrade_quote(session, symbol)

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
    results = [_fetch_settrade_quote(session, s) for s in symbols]

    if raw:
        return results

    if not results:
        return pd.DataFrame()

    df = pd.DataFrame(results)
    if "symbol" in df.columns:
        df = df.set_index("symbol")
    return df


def _fetch_settrade_quote(session: Session, symbol: str) -> dict[str, Any]:
    """Internal: fetch and parse a quote from Settrade."""
    url = f"{SETTRADE_QUOTE_URL}?txtSymbol={symbol}"

    try:
        html = safe_get_html(session.http, url)
    except Exception as e:
        raise InvalidSymbolError(
            f"Failed to fetch quote for {symbol}: {e}", symbol=symbol
        ) from e

    soup = parse_html(html)

    # Check for invalid symbol
    if "ไม่พบหลักทรัพย์" in html or "not found" in html.lower():
        raise InvalidSymbolError(
            f"Symbol not found: {symbol}", symbol=symbol
        )

    result: dict[str, Any] = {
        "symbol": symbol,
        "last": None,
        "bid": None,
        "offer": None,
        "open": None,
        "high": None,
        "low": None,
        "volume": None,
        "value": None,
        "change": None,
        "percent_change": None,
        "time": datetime.now().isoformat(),
    }

    # Parse key-value pairs from Settrade page
    # Settrade uses specific CSS classes for price data
    try:
        # Last price
        last_el = soup.select_one(".value.txtPrice, #MainContent_lblPrice, .price-value")
        if last_el:
            result["last"] = safe_float(last_el.get_text(strip=True))

        # Bid / Offer
        bid_el = soup.select_one("#MainContent_lblBid, .bid-value")
        if bid_el:
            result["bid"] = safe_float(bid_el.get_text(strip=True))

        offer_el = soup.select_one("#MainContent_lblOffer, .offer-value")
        if offer_el:
            result["offer"] = safe_float(offer_el.get_text(strip=True))

        # Open / High / Low
        open_el = soup.select_one("#MainContent_lblOpen, .open-value")
        if open_el:
            result["open"] = safe_float(open_el.get_text(strip=True))

        high_el = soup.select_one("#MainContent_lblHigh, .high-value")
        if high_el:
            result["high"] = safe_float(high_el.get_text(strip=True))

        low_el = soup.select_one("#MainContent_lblLow, .low-value")
        if low_el:
            result["low"] = safe_float(low_el.get_text(strip=True))

        # Volume
        vol_el = soup.select_one("#MainContent_lblVolume, .volume-value")
        if vol_el:
            result["volume"] = safe_int(vol_el.get_text(strip=True))

        # Change
        chg_el = soup.select_one("#MainContent_lblChange, .change-value")
        if chg_el:
            result["change"] = safe_float(chg_el.get_text(strip=True))

        # Percent change
        pct_el = soup.select_one("#MainContent_lblPercentChange, .percent-change")
        if pct_el:
            pct_text = pct_el.get_text(strip=True).replace("%", "")
            result["percent_change"] = safe_float(pct_text)

    except Exception:
        # Fallback: try to find any table with price data
        table = soup.find("table")
        if table:
            rows = table.find_all("tr")
            for row in rows:
                cells = row.find_all("td")
                if len(cells) == 2:
                    key = cells[0].get_text(strip=True).lower()
                    val = cells[1].get_text(strip=True)
                    if "ล่าสุด" in key or "last" in key:
                        result["last"] = safe_float(val)
                    elif "เสนอซื้อ" in key or "bid" in key:
                        result["bid"] = safe_float(val)
                    elif "เสนอขาย" in key or "offer" in key:
                        result["offer"] = safe_float(val)
                    elif "เปิด" in key or "open" in key:
                        result["open"] = safe_float(val)
                    elif "สูงสุด" in key or "high" in key:
                        result["high"] = safe_float(val)
                    elif "ต่ำสุด" in key or "low" in key:
                        result["low"] = safe_float(val)
                    elif "ปริมาณ" in key or "volume" in key:
                        result["volume"] = safe_int(val)
                    elif "เปลี่ยนแปลง" in key or "change" in key:
                        result["change"] = safe_float(val)

    return result
