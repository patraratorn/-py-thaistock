"""Key financial ratios for a company."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.core.exceptions import InvalidSymbolError
from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.http import safe_get_html
from py_thaistock.utils.parsers import parse_html, safe_float
from py_thaistock.utils.symbols import normalize_symbol

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

SETTRADE_FINANCIAL_URL = "https://www.settrade.com/C05_StockFinancial_p1.jsp"


@retry_on_failure(max_attempts=3)
@cache_result(ttl=21600)  # 6h cache
def get_ratios(
    session: Session,
    symbol: str,
    raw: bool = False,
) -> pd.DataFrame | dict[str, Any]:
    """Get key financial ratios for a company.

    Args:
        session: The shared Session instance.
        symbol: Stock symbol, e.g. ``"PTT"``.
        raw: Return raw dict instead of DataFrame.

    Returns:
        DataFrame with financial ratios: ROE, ROA, D/E ratio, current ratio,
        gross margin, net margin, asset turnover, etc.
    """
    symbol = normalize_symbol(symbol)

    result: dict[str, Any] = {
        "symbol": symbol,
        "roe": None,  # Return on Equity
        "roa": None,  # Return on Assets
        "de_ratio": None,  # Debt to Equity
        "current_ratio": None,
        "quick_ratio": None,
        "gross_margin": None,
        "operating_margin": None,
        "net_margin": None,
        "asset_turnover": None,
        "inventory_turnover": None,
        "interest_coverage": None,
        "total_asset": None,
        "total_liability": None,
        "total_equity": None,
        "revenue_ttm": None,
        "net_profit_ttm": None,
    }

    try:
        url = f"{SETTRADE_FINANCIAL_URL}?txtSymbol={symbol}"
        html = safe_get_html(session.http, url)
        soup = parse_html(html)

        if "ไม่พบข้อมูล" in html or "ไม่พบหลักทรัพย์" in html:
            raise InvalidSymbolError(f"Symbol not found: {symbol}", symbol=symbol)

        # Parse key-value pairs from financial ratio table
        tables = soup.select("table.table-info, table.table-striped")
        for table in tables:
            rows = table.find_all("tr")
            for row in rows:
                cells = row.find_all("td")
                if len(cells) >= 2:
                    key = cells[0].get_text(strip=True)
                    val = cells[1].get_text(strip=True)
                    _map_ratio_field(result, key, val)

    except InvalidSymbolError:
        raise
    except Exception:
        pass

    if raw:
        return result

    return pd.DataFrame([result]).set_index("symbol")


def _map_ratio_field(result: dict[str, Any], key: str, val: str) -> None:
    """Map a financial ratio label to the result dict."""
    mapping: dict[str, list[str]] = {
        "roe": ["roe", "return on equity", "อัตราผลตอบแทนต่อส่วนผู้ถือหุ้น"],
        "roa": ["roa", "return on assets", "อัตราผลตอบแทนต่อสินทรัพย์"],
        "de_ratio": ["d/e", "debt to equity", "debt/equity", "อัตราหนี้สินต่อทุน"],
        "current_ratio": ["current ratio", "current", "อัตราส่วนสภาพคล่อง"],
        "quick_ratio": ["quick ratio", "quick", "อัตราส่วนสภาพคล่องหมุนเร็ว"],
        "gross_margin": ["gross margin", "gross profit margin", "อัตรากำไรขั้นต้น"],
        "operating_margin": [
            "operating margin",
            "operating profit margin",
            "อัตรากำไรจากการดำเนินงาน",
        ],
        "net_margin": ["net margin", "net profit margin", "อัตรากำไรสุทธิ"],
        "asset_turnover": [
            "asset turnover",
            "total asset turnover",
            "อัตราหมุนเวียนสินทรัพย์",
        ],
        "interest_coverage": [
            "interest coverage",
            "interest coverage ratio",
            "อัตราส่วนความสามารถในการจ่ายดอกเบี้ย",
        ],
        "total_asset": ["total asset", "total assets", "สินทรัพย์รวม"],
        "total_liability": [
            "total liability",
            "total liabilities",
            "หนี้สินรวม",
        ],
        "total_equity": [
            "total equity",
            "shareholders equity",
            "ส่วนผู้ถือหุ้น",
        ],
        "revenue_ttm": ["revenue", "total revenue", "รายได้รวม"],
        "net_profit_ttm": [
            "net profit",
            "net income",
            "กำไรสุทธิ",
        ],
    }

    key_lower = key.lower()
    for field, labels in mapping.items():
        if result[field] is not None:
            continue
        if any(label in key_lower for label in labels):
            result[field] = safe_float(val)
            break
