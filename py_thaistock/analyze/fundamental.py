"""Fundamental analysis — valuation scoring, sector comparison, dividend quality.

All scoring is formula-based from real data. No AI hallucination.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from py_thaistock.core.session import Session


@dataclass
class FundamentalResult:
    """Fundamental analysis of a stock."""

    symbol: str

    # Key ratios
    pe: float | None = None
    pbv: float | None = None
    dividend_yield: float | None = None
    beta: float | None = None
    market_cap: float | None = None

    # Scores (0-100 each)
    valuation_score: int = 0  # PE + PBV relative value
    dividend_score: int = 0   # dividend quality
    risk_score: int = 0       # lower risk = higher score

    # Overall
    score: int = 0
    summary: str = ""
    details: list[str] = field(default_factory=list)


# Thai market sector averages (reference data, updated periodically)
# PE, PBV, Div Yield%
SECTOR_BENCHMARKS: dict[str, dict[str, float]] = {
    "ENERG": {"pe": 12.0, "pbv": 1.1, "div_yield": 3.5},
    "BANK": {"pe": 9.0, "pbv": 0.8, "div_yield": 3.0},
    "ICT": {"pe": 18.0, "pbv": 3.0, "div_yield": 1.5},
    "COMM": {"pe": 15.0, "pbv": 2.0, "div_yield": 2.0},
    "PROP": {"pe": 12.0, "pbv": 0.9, "div_yield": 4.0},
    "TRANS": {"pe": 16.0, "pbv": 1.5, "div_yield": 2.0},
    "FOOD": {"pe": 18.0, "pbv": 2.5, "div_yield": 2.0},
    "PETRO": {"pe": 10.0, "pbv": 1.0, "div_yield": 4.0},
    "HELTH": {"pe": 22.0, "pbv": 4.0, "div_yield": 1.0},
    "CONS": {"pe": 20.0, "pbv": 3.0, "div_yield": 1.5},
    "ELEC": {"pe": 14.0, "pbv": 1.3, "div_yield": 3.5},
    "TOURISM": {"pe": 18.0, "pbv": 2.5, "div_yield": 1.5},
}
DEFAULT_BENCHMARK = {"pe": 14.0, "pbv": 1.5, "div_yield": 2.5}


def analyze_fundamental(session: Session, symbol: str) -> FundamentalResult:
    """Run fundamental analysis on a stock.

    Compares key ratios against sector benchmarks to score valuation,
    dividend quality, and risk profile.

    Args:
        session: Session for data fetching.
        symbol: Stock symbol, e.g. "PTT".

    Returns:
        FundamentalResult with scores and summary.
    """
    from py_thaistock.fundamental.profile import get_profile

    df = get_profile(session, symbol)

    if df is None or len(df) == 0:
        return FundamentalResult(symbol=symbol, summary="No fundamental data available")

    row = df.iloc[0]
    details: list[str] = []
    total_score = 0

    pe = _safe_float(row.get("trailing_pe"))
    pbv = _safe_float(row.get("price_to_book"))
    div_yield = _safe_float(row.get("dividend_yield"))
    beta = _safe_float(row.get("beta"))
    market_cap = _safe_float(row.get("market_cap"))

    result = FundamentalResult(
        symbol=symbol,
        pe=pe,
        pbv=pbv,
        dividend_yield=div_yield,
        beta=beta,
        market_cap=market_cap,
    )

    # Get sector benchmark
    sector = row.get("sector") or ""
    benchmark = SECTOR_BENCHMARKS.get(sector.upper()[:5], DEFAULT_BENCHMARK)

    # ── Valuation Score (PE + PBV vs sector) ────────────
    val_score = 50
    if pe and pe > 0:
        sector_pe = benchmark["pe"]
        if pe < sector_pe * 0.7:
            val_score += 25
            details.append(f"P/E={pe:.1f} (ต่ำกว่า sector {sector_pe:.1f} มาก) -> undervalued")
        elif pe < sector_pe:
            val_score += 15
            details.append(f"P/E={pe:.1f} (ต่ำกว่า sector {sector_pe:.1f}) -> slightly undervalued")
        elif pe < sector_pe * 1.3:
            val_score += 0
            details.append(f"P/E={pe:.1f} (ใกล้เคียง sector {sector_pe:.1f}) -> fair value")
        else:
            val_score -= 15
            details.append(f"P/E={pe:.1f} (สูงกว่า sector {sector_pe:.1f}) -> overvalued")
    else:
        details.append("P/E: negative or N/A (earnings negative) -> no score")

    if pbv and pbv > 0:
        sector_pbv = benchmark["pbv"]
        if pbv < sector_pbv * 0.7:
            val_score += 20
            details.append(f"P/BV={pbv:.2f} (ต่ำกว่า sector {sector_pbv:.2f}) -> cheap")
        elif pbv < sector_pbv:
            val_score += 10
            details.append(f"P/BV={pbv:.2f} (ต่ำกว่า sector {sector_pbv:.2f}) -> fair")
        else:
            val_score -= 5
            details.append(f"P/BV={pbv:.2f} (สูงกว่า sector {sector_pbv:.2f}) -> premium")

    result.valuation_score = max(0, min(100, val_score))
    total_score += result.valuation_score

    # ── Dividend Score ──────────────────────────────────
    div_score = 50
    if div_yield and div_yield > 0:
        sector_div = benchmark["div_yield"]
        if div_yield >= sector_div * 1.5:
            div_score += 30
            details.append(f"Div Yield={div_yield:.1f}% (สูงกว่า sector {sector_div:.1f}% มาก)")
        elif div_yield >= sector_div:
            div_score += 15
            details.append(f"Div Yield={div_yield:.1f}% (สูงกว่า sector {sector_div:.1f}%)")
        elif div_yield > 0:
            div_score += 5
            details.append(f"Div Yield={div_yield:.1f}% (มีปันผล)")
    else:
        div_score = 0
        details.append("No dividend (growth or loss-making company)")

    result.dividend_score = max(0, min(100, div_score))
    total_score += result.dividend_score

    # ── Risk Score ──────────────────────────────────────
    risk_score = 50
    if beta and beta > 0:
        if beta < 0.7:
            risk_score += 25
            details.append(f"Beta={beta:.2f} (low risk — less volatile than market)")
        elif beta < 1.0:
            risk_score += 10
            details.append(f"Beta={beta:.2f} (moderate risk)")
        elif beta < 1.5:
            risk_score -= 5
            details.append(f"Beta={beta:.2f} (above average risk)")
        else:
            risk_score -= 15
            details.append(f"Beta={beta:.2f} (high risk — much more volatile)")
    else:
        risk_score = 50  # neutral if unknown
        details.append("Beta: N/A — risk rating neutral")

    result.risk_score = max(0, min(100, risk_score))
    total_score += result.risk_score

    # ── Final Score (weighted) ──────────────────────────
    # Weight: 50% valuation + 25% dividend + 25% risk
    result.score = int(
        result.valuation_score * 0.5
        + result.dividend_score * 0.25
        + result.risk_score * 0.25
    )
    result.details = details

    # Summary
    if result.score >= 70:
        result.summary = "Fundamental: UNDERVALUED — Good entry opportunity"
    elif result.score >= 55:
        result.summary = "Fundamental: FAIR VALUE — Reasonable price"
    elif result.score >= 40:
        result.summary = "Fundamental: SLIGHTLY OVERVALUED — Wait for better price"
    else:
        result.summary = "Fundamental: OVERVALUED or weak fundamentals — Avoid"

    return result


def _safe_float(val) -> float | None:
    """Safely convert a value to float."""
    if val is None:
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None
