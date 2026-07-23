"""Company profile and key statistics."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.core.exceptions import InvalidSymbolError
from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.http import safe_get_html
from py_thaistock.utils.parsers import (
    clean_number,
    parse_html,
    safe_float,
    safe_int,
)
from py_thaistock.utils.symbols import normalize_symbol

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

SETTRADE_PROFILE_URL = "https://www.settrade.com/C04_StockQuote_p1.jsp"
SET_INFO_URL = "https://www.set.or.th/th/market/product/stock/quote"


@retry_on_failure(max_attempts=3)
@cache_result(ttl=3600)  # 1h cache — profile data changes infrequently
def get_profile(
    session: Session,
    symbol: str,
    raw: bool = False,
) -> pd.DataFrame | dict[str, Any]:
    """Get a company's profile and key statistics.

    Args:
        session: The shared Session instance.
        symbol: Stock symbol, e.g. ``"PTT"``.
        raw: Return raw dict instead of DataFrame.

    Returns:
        DataFrame with keys like: symbol, name, sector, industry,
        shares_outstanding, par_value, market_cap, pe, pbv, dividend_yield,
        listed_date, website.
    """
    symbol = normalize_symbol(symbol)

    result: dict[str, Any] = {
        "symbol": symbol,
        "name": None,
        "name_en": None,
        "sector": None,
        "industry": None,
        "market": None,
        "shares_outstanding": None,
        "par_value": None,
        "market_cap": None,
        "pe": None,
        "pbv": None,
        "dividend_yield": None,
        "eps": None,
        "book_value_per_share": None,
        "listed_date": None,
        "website": None,
    }

    # Try Settrade profile page for overview data
    try:
        url = f"{SETTRADE_PROFILE_URL}?txtSymbol={symbol}"
        html = safe_get_html(session.http, url)
        soup = parse_html(html)

        if "ไม่พบหลักทรัพย์" in html:
            raise InvalidSymbolError(f"Symbol not found: {symbol}", symbol=symbol)

        # Parse key-value pairs from profile/overview tables
        profile_tables = soup.select("table.table-info, table.table-striped")
        for table in profile_tables:
            rows = table.find_all("tr")
            for row in rows:
                cells = row.find_all("td")
                if len(cells) >= 2:
                    key = cells[0].get_text(strip=True).lower()
                    val = cells[1].get_text(strip=True)

                    _map_profile_field(result, key, val)

        # Company name
        name_el = soup.select_one("h1, .company-name, #MainContent_lblCompanyName")
        if name_el:
            result["name"] = name_el.get_text(strip=True)

    except InvalidSymbolError:
        raise
    except Exception:
        pass

    if raw:
        return result

    return pd.DataFrame([result]).set_index("symbol")


def _map_profile_field(result: dict[str, Any], key: str, val: str) -> None:
    """Map a Thai/English field label to the result dict."""
    mapping: dict[str, list[str]] = {
        "name": ["ชื่อบริษัท", "company name", "name"],
        "sector": ["หมวดธุรกิจ", "sector", "industry sector"],
        "industry": ["กลุ่มอุตสาหกรรม", "industry group"],
        "market": ["ตลาด", "market"],
        "shares_outstanding": ["จำนวนหุ้นจดทะเบียน", "outstanding shares", "listed shares"],
        "par_value": ["มูลค่าที่ตราไว้", "par value"],
        "market_cap": ["มูลค่าหลักทรัพย์ตามราคาตลาด", "market cap", "market capitalization"],
        "pe": ["p/e", "pe", "price/earning"],
        "pbv": ["p/bv", "pbv", "price/book value"],
        "dividend_yield": ["อัตราเงินปันผล", "dividend yield"],
        "eps": ["กำไรต่อหุ้น", "eps", "earnings per share"],
        "book_value_per_share": ["มูลค่าทางบัญชีต่อหุ้น", "book value per share", "bvps"],
        "listed_date": ["วันที่จดทะเบียน", "listed date"],
        "website": ["เว็บไซต์", "website"],
    }

    for field, labels in mapping.items():
        if result[field] is not None:
            continue
        if any(label in key for label in labels):
            result[field] = val
            break
