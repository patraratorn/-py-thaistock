"""Consensus engine — combines technical + fundamental into BUY / SELL / HOLD.

Weighted scoring with clear rationale for every recommendation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from py_thaistock.core.session import Session


@dataclass
class AnalysisResult:
    """Complete stock analysis with BUY / SELL / HOLD recommendation."""

    symbol: str
    name: str = ""
    price: float | None = None
    currency: str = "THB"
    change_pct: float | None = None

    # Scores
    technical_score: int = 0
    fundamental_score: int = 0
    overall_score: int = 0  # 0-100

    # Recommendation
    recommendation: str = ""  # "BUY", "SELL", "HOLD", "STRONG_BUY", "STRONG_SELL"
    target_price: float | None = None
    stop_loss: float | None = None
    upside_pct: float | None = None
    downside_pct: float | None = None

    # Details
    reasons_to_buy: list[str] = field(default_factory=list)
    reasons_to_sell: list[str] = field(default_factory=list)
    risk_factors: list[str] = field(default_factory=list)

    # Full display text (formatted)
    display: str = ""


def analyze(session: Session, symbol: str, weight_technical: float = 0.45,
            weight_fundamental: float = 0.35, weight_risk: float = 0.20) -> AnalysisResult:
    """Run full analysis and return a BUY/SELL/HOLD recommendation.

    Args:
        session: Session for data fetching.
        symbol: Stock symbol, e.g. "PTT".
        weight_technical: Weight for technical analysis (default 45%).
        weight_fundamental: Weight for fundamental analysis (default 35%).
        weight_risk: Weight for risk factors (default 20%).

    Returns:
        AnalysisResult with recommendation, scores, reasons, and formatted display.
    """
    from py_thaistock.analyze.fundamental import analyze_fundamental
    from py_thaistock.analyze.technical import analyze_technical
    from py_thaistock.fundamental.profile import get_profile
    from py_thaistock.price.quote import get_quote

    symbol = symbol.strip().upper()

    # Fetch data
    tech = analyze_technical(session, symbol)
    fund = analyze_fundamental(session, symbol)

    # Get basic info
    name = ""
    try:
        quote = get_quote(session, symbol)
        if quote is not None and len(quote) > 0:
            q = quote.iloc[0]
            price = q.get("last")
            change_pct = q.get("percent_change")
            currency = q.get("currency", "THB")
    except Exception:
        price = tech.price
        change_pct = None
        currency = "THB"

    try:
        profile = get_profile(session, symbol)
        if profile is not None and len(profile) > 0:
            name = profile.iloc[0].get("name") or ""
    except Exception:
        pass

    # ── Scoring ─────────────────────────────────────────
    overall = (
        weight_technical * tech.score
        + weight_fundamental * fund.score
        + weight_risk * fund.risk_score
    )
    overall = max(0, min(100, int(overall)))

    # ── Recommendation ──────────────────────────────────
    if overall >= 75:
        rec = "STRONG BUY"
        emoji = "[BUY++]"
    elif overall >= 60:
        rec = "BUY"
        emoji = "[BUY]"
    elif overall >= 45:
        rec = "HOLD"
        emoji = "[HOLD]"
    elif overall >= 30:
        rec = "SELL"
        emoji = "[SELL]"
    else:
        rec = "STRONG SELL"
        emoji = "[SELL--]"

    # ── Price Targets ───────────────────────────────────
    price_now = price or tech.price or 0
    if tech.resistance_levels:
        target_price = tech.resistance_levels[0]
    else:
        target_price = price_now * 1.07 if price_now else None

    if tech.support_levels:
        stop_loss = tech.support_levels[0]
    else:
        stop_loss = price_now * 0.92 if price_now else None

    upside = ((target_price - price_now) / price_now * 100) if price_now and target_price else None
    downside = ((price_now - stop_loss) / price_now * 100) if price_now and stop_loss else None

    # ── Reasons ─────────────────────────────────────────
    buy_reasons = []
    sell_reasons = []
    risks = []

    for s in tech.signals:
        if "bullish" in s.lower() or "oversold" in s.lower() or "above" in s.lower():
            buy_reasons.append(s)
        elif "bearish" in s.lower() or "overbought" in s.lower() or "below" in s.lower():
            sell_reasons.append(s)
        else:
            risks.append(s)

    for d in fund.details:
        if "undervalued" in d.lower() or "ถูกกว่า" in d or "สูงกว่า" in d:
            buy_reasons.append(d)
        elif "overvalued" in d.lower() or "แพง" in d or "negative" in d.lower():
            sell_reasons.append(d)
        else:
            risks.append(d)

    if tech.volume_signal == "high":
        risks.append(f"Volume {round((tech.latest_volume or 0) / (tech.avg_volume_20d or 1), 1)}x average — unusual activity")

    # ── Build Display ───────────────────────────────────
    lines = []
    header = f"{symbol}"
    if name:
        header += f" — {name}"
    lines.append("=" * 55)
    lines.append(f"  {header}")
    lines.append("=" * 55)

    if price_now:
        chg_str = f" ({change_pct:+.2f}%)" if change_pct is not None else ""
        lines.append(f"  Price: {price_now:.2f} {currency}{chg_str}")

    lines.append("")
    lines.append(f"  RECOMMENDATION: {emoji} {rec} (Score: {overall}/100)")
    lines.append("")

    # Technical
    lines.append("  ── Technical ({:.0f}/100) ──".format(tech.score))
    lines.append(f"  RSI(14): {tech.rsi or 'N/A'}  |  MACD: {tech.macd_signal}")
    lines.append(f"  MA50: {tech.ma_50 or 'N/A'}  |  MA200: {tech.ma_200 or 'N/A'}")
    lines.append(f"  Bollinger: {tech.bb_position}  |  Trend: {tech.trend}")

    if tech.support_levels:
        lines.append(f"  Support: {', '.join(f'{s:.2f}' for s in tech.support_levels[:3])}")
    if tech.resistance_levels:
        lines.append(f"  Resistance: {', '.join(f'{r:.2f}' for r in tech.resistance_levels[:3])}")

    lines.append("")

    # Fundamental
    lines.append(f"  ── Fundamental ({fund.score}/100) ──")
    lines.append(f"  P/E: {fund.pe or 'N/A'}  |  P/BV: {fund.pbv or 'N/A'}  |  Div Yield: {f'{fund.dividend_yield:.1f}%' if fund.dividend_yield else 'N/A'}")
    lines.append(f"  Beta: {fund.beta or 'N/A'}  |  Valuation: {fund.valuation_score}/100")
    lines.append("")

    # Reasons
    if buy_reasons:
        lines.append("  Reasons to BUY:")
        for r in buy_reasons[:4]:
            lines.append(f"    + {r}")
    if sell_reasons:
        lines.append("  Reasons to SELL / CAUTION:")
        for r in sell_reasons[:4]:
            lines.append(f"    - {r}")
    if risks:
        lines.append("  Risk Factors:")
        for r in risks[:3]:
            lines.append(f"    ! {r}")

    lines.append("")

    # Targets
    if target_price and price_now:
        lines.append(f"  Target: {target_price:.2f} (+{upside:.1f}%)  |  Stop: {stop_loss:.2f} (-{downside:.1f}%)")
    lines.append("=" * 55)

    return AnalysisResult(
        symbol=symbol,
        name=name,
        price=price_now,
        currency=currency,
        change_pct=change_pct,
        technical_score=tech.score,
        fundamental_score=fund.score,
        overall_score=overall,
        recommendation=rec,
        target_price=target_price,
        stop_loss=stop_loss,
        upside_pct=upside,
        downside_pct=downside,
        reasons_to_buy=buy_reasons,
        reasons_to_sell=sell_reasons,
        risk_factors=risks,
        display="\n".join(lines),
    )
