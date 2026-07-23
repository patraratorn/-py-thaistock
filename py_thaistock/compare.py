"""Side-by-side stock comparison."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import pandas as pd

if TYPE_CHECKING:
    from py_thaistock.core.session import Session


@dataclass
class CompareResult:
    """Side-by-side comparison of multiple stocks."""

    symbols: list[str]
    dataframe: pd.DataFrame
    display: str = ""
    winner: str = ""
    summary: str = ""


def compare(
    session: Session,
    symbols: list[str],
    metrics: list[str] | None = None,
    raw: bool = False,
) -> CompareResult:
    """Compare multiple stocks side-by-side.

    Args:
        session: Shared Session.
        symbols: List of stock symbols.
        metrics: Which metrics to compare (default: price, change, high/low, volume).
        raw: Return raw DataFrame instead of formatted result.

    Returns:
        CompareResult with DataFrame and formatted display.
    """
    from py_thaistock.fundamental.profile import get_profile
    from py_thaistock.price.quote import get_quote

    if metrics is None:
        metrics = ["price", "change_pct", "high", "low", "volume"]

    all_quotes = []
    for s in symbols:
        try:
            q = get_quote(session, s, raw=True)
            if q:
                q["symbol"] = s
                all_quotes.append(q)
        except Exception:
            pass

    if not all_quotes:
        return CompareResult(
            symbols=symbols,
            dataframe=pd.DataFrame(),
            display="No data available for comparison.",
        )

    # Build comparison table
    rows = []
    for q in all_quotes:
        row = {
            "Symbol": q.get("symbol", "?"),
            "Price": q.get("last"),
            "Change%": q.get("percent_change"),
            "Volume": q.get("volume"),
            "High": q.get("high"),
            "Low": q.get("low"),
            "52W High": q.get("fifty_two_week_high"),
            "52W Low": q.get("fifty_two_week_low"),
        }
        rows.append(row)

    df = pd.DataFrame(rows)
    if "Symbol" in df.columns:
        df = df.set_index("Symbol")

    if raw:
        return CompareResult(symbols=symbols, dataframe=df)

    # Build display
    lines = ["=" * 70]
    lines.append("  STOCK COMPARISON")
    lines.append("=" * 70)
    lines.append("")

    for r in rows:
        sym = r["Symbol"]
        p = r["Price"]
        ch = r["Change%"]
        v = r["Volume"]
        lines.append(
            f"  {sym:8s} | Price: {p if p else 'N/A':>8} | "
            f"Change: {ch if ch is not None else 'N/A':>+8}% | "
            f"Vol: {v if v else 'N/A':>12,}"
        )

    lines.append("")
    lines.append("  Key takeaways:")
    lines.append("  " + "-" * 50)

    # Determine best performer
    best = max(rows, key=lambda r: r["Change%"] or -999)
    worst = min(rows, key=lambda r: r["Change%"] or 999)
    lines.append(f"  Best performer:  {best['Symbol']} ({best['Change%']:+.2f}%)")
    lines.append(f"  Worst performer: {worst['Symbol']} ({worst['Change%']:+.2f}%)")

    high_vol = max(rows, key=lambda r: r["Volume"] or 0)
    lines.append(f"  Most active:     {high_vol['Symbol']} (Vol: {high_vol['Volume']:,})")

    lines.append("=" * 70)

    return CompareResult(
        symbols=symbols,
        dataframe=df,
        display="\n".join(lines),
        winner=best["Symbol"],
        summary=f"Best: {best['Symbol']} ({best['Change%']:+.2f}%) | Worst: {worst['Symbol']} ({worst['Change%']:+.2f}%)",
    )
