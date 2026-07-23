"""Financial statements — income statement, balance sheet, cash flow."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pandas as pd

from py_thaistock.core.exceptions import InvalidSymbolError
from py_thaistock.utils.decorators import cache_result, retry_on_failure
from py_thaistock.utils.http import safe_get_html
from py_thaistock.utils.parsers import parse_html, safe_float, table_to_rows
from py_thaistock.utils.symbols import normalize_symbol

if TYPE_CHECKING:
    from py_thaistock.core.session import Session

# SET company financial statement page
SET_FINANCIAL_URL = "https://www.set.or.th/th/market/product/stock/quote/{symbol}/financial-statement"


@retry_on_failure(max_attempts=3)
@cache_result(ttl=21600)  # 6h — financial statements update quarterly
def get_income_statement(
    session: Session,
    symbol: str,
    period: str = "quarterly",
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get income statement (งบกำไรขาดทุน).

    Args:
        session: The shared Session instance.
        symbol: Stock symbol.
        period: ``"quarterly"`` or ``"annual"``.
        raw: Return raw list instead of DataFrame.
    """
    return _get_statement(
        session, symbol, statement_type="income", period=period, raw=raw
    )


@retry_on_failure(max_attempts=3)
@cache_result(ttl=21600)
def get_balance_sheet(
    session: Session,
    symbol: str,
    period: str = "quarterly",
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get balance sheet (งบดุล).

    Args:
        session: The shared Session instance.
        symbol: Stock symbol.
        period: ``"quarterly"`` or ``"annual"``.
        raw: Return raw list instead of DataFrame.
    """
    return _get_statement(
        session, symbol, statement_type="balance", period=period, raw=raw
    )


@retry_on_failure(max_attempts=3)
@cache_result(ttl=21600)
def get_cash_flow(
    session: Session,
    symbol: str,
    period: str = "quarterly",
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Get cash flow statement (งบกระแสเงินสด).

    Args:
        session: The shared Session instance.
        symbol: Stock symbol.
        period: ``"quarterly"`` or ``"annual"``.
        raw: Return raw list instead of DataFrame.
    """
    return _get_statement(
        session, symbol, statement_type="cashflow", period=period, raw=raw
    )


def _get_statement(
    session: Session,
    symbol: str,
    statement_type: str,
    period: str = "quarterly",
    raw: bool = False,
) -> pd.DataFrame | list[dict[str, Any]]:
    """Internal: fetch and parse a financial statement."""
    symbol = normalize_symbol(symbol)

    url = SET_FINANCIAL_URL.format(symbol=symbol)

    try:
        html = safe_get_html(session.http, url)
    except Exception as e:
        raise InvalidSymbolError(
            f"Failed to fetch financial data for {symbol}: {e}", symbol=symbol
        ) from e

    soup = parse_html(html)

    # SET financial statements are typically in tables
    tables = soup.find_all("table")

    # Find the right table for the statement type
    records: list[dict[str, Any]] = []
    target_table = None

    # Look for table headers that match the statement type
    for table in tables:
        header_text = table.get_text().lower()
        if statement_type == "income":
            if any(
                kw in header_text
                for kw in ["กำไรขาดทุน", "income", "revenue", "รายได้"]
            ):
                target_table = table
                break
        elif statement_type == "balance":
            if any(
                kw in header_text
                for kw in ["งบดุล", "balance sheet", "สินทรัพย์", "asset"]
            ):
                target_table = table
                break
        elif statement_type == "cashflow":
            if any(
                kw in header_text
                for kw in ["กระแสเงินสด", "cash flow", "cashflow"]
            ):
                target_table = table
                break

    if target_table is None and tables:
        # Fallback: use first substantial table
        for table in tables:
            rows = table.find_all("tr")
            if len(rows) > 3:
                target_table = table
                break

    if target_table is None:
        if raw:
            return []
        return pd.DataFrame()

    rows = table_to_rows(target_table)

    # First row: period headers (column dates)
    if not rows:
        if raw:
            return []
        return pd.DataFrame()

    # Parse header: first col is line item name, remaining are periods
    headers = rows[0]
    periods_list = headers[1:]  # Skip "รายการ" / "Item" column

    for row in rows[1:]:
        item_name = row[0] if row else ""
        for i, val in enumerate(row[1:]):
            if i >= len(periods_list):
                break
            records.append(
                {
                    "item": item_name,
                    "period": periods_list[i],
                    "value": safe_float(val),
                }
            )

    if raw:
        return records

    if not records:
        return pd.DataFrame(columns=["item", "period", "value"])

    df = pd.DataFrame(records)
    # Pivot: items as rows, periods as columns
    try:
        df = df.pivot(index="item", columns="period", values="value")
        df = df.reset_index()
    except Exception:
        pass  # Return as-is if pivot fails
    return df
