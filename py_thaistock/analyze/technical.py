"""Technical analysis — RSI, MACD, Moving Averages, Bollinger Bands, etc.

All calculations are pure math from OHLCV data. No AI hallucination.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import pandas as pd

if TYPE_CHECKING:
    from py_thaistock.core.session import Session


@dataclass
class TechnicalResult:
    """Complete technical analysis of a stock."""

    symbol: str
    price: float | None = None

    # RSI
    rsi: float | None = None
    rsi_signal: str = ""  # "overbought", "oversold", "neutral"

    # MACD
    macd: float | None = None
    macd_signal_line: float | None = None
    macd_histogram: float | None = None
    macd_signal: str = ""  # "bullish", "bearish", "neutral"

    # Moving Averages
    ma_5: float | None = None
    ma_20: float | None = None
    ma_50: float | None = None
    ma_200: float | None = None
    price_vs_ma50_pct: float | None = None
    price_vs_ma200_pct: float | None = None
    ma_signal: str = ""  # "bullish" (price above key MAs), "bearish", "mixed"

    # Bollinger Bands
    bb_upper: float | None = None
    bb_middle: float | None = None
    bb_lower: float | None = None
    bb_position: str = ""  # "near_upper", "near_lower", "middle"

    # Support / Resistance
    support_levels: list[float] = field(default_factory=list)
    resistance_levels: list[float] = field(default_factory=list)

    # Volume
    avg_volume_20d: float | None = None
    latest_volume: float | None = None
    volume_signal: str = ""  # "high", "normal", "low"

    # Trend
    trend: str = ""  # "uptrend", "downtrend", "sideways"

    # Overall score (0-100)
    score: int = 0
    summary: str = ""
    signals: list[str] = field(default_factory=list)


def analyze_technical(session: Session, symbol: str) -> TechnicalResult:
    """Run full technical analysis on a stock.

    Args:
        session: Session for data fetching.
        symbol: Stock symbol, e.g. "PTT".

    Returns:
        TechnicalResult with all indicators and a summary score.
    """
    from py_thaistock.price.historical import get_history

    # Fetch 1 year of daily data for robust indicator calculation
    df = get_history(session, symbol, interval="1d")

    if df is None or len(df) < 20:
        return TechnicalResult(symbol=symbol, summary="Not enough data (need 20+ trading days)")

    close = df["close"].dropna()
    if len(close) < 20:
        return TechnicalResult(symbol=symbol, summary="Not enough closing price data")

    price = float(close.iloc[-1])
    result = TechnicalResult(symbol=symbol, price=price)
    signals: list[str] = []
    score = 50  # Start neutral

    # ── RSI (14-day) ────────────────────────────────────
    rsi_val = _calc_rsi(close, period=14)
    result.rsi = rsi_val
    if rsi_val is not None:
        if rsi_val > 70:
            result.rsi_signal = "overbought"
            signals.append(f"RSI={rsi_val:.1f} (Overbought > 70)")
            score -= 15
        elif rsi_val < 30:
            result.rsi_signal = "oversold"
            signals.append(f"RSI={rsi_val:.1f} (Oversold < 30)")
            score += 15
        else:
            result.rsi_signal = "neutral"

    # ── MACD (12, 26, 9) ────────────────────────────────
    macd_val, signal_val, hist_val = _calc_macd(close)
    result.macd = macd_val
    result.macd_signal_line = signal_val
    result.macd_histogram = hist_val
    if macd_val is not None and signal_val is not None:
        if macd_val > signal_val:
            result.macd_signal = "bullish"
            signals.append("MACD: Bullish (above signal line)")
            score += 10
        else:
            result.macd_signal = "bearish"
            signals.append("MACD: Bearish (below signal line)")
            score -= 10

    # ── Moving Averages ─────────────────────────────────
    if len(close) >= 5:
        result.ma_5 = round(float(close.iloc[-5:].mean()), 2)
    if len(close) >= 20:
        result.ma_20 = round(float(close.iloc[-20:].mean()), 2)
    if len(close) >= 50:
        result.ma_50 = round(float(close.iloc[-50:].mean()), 2)
    if len(close) >= 200:
        result.ma_200 = round(float(close.iloc[-200:].mean()), 2)

    if result.ma_50:
        result.price_vs_ma50_pct = round((price - result.ma_50) / result.ma_50 * 100, 1)
    if result.ma_200:
        result.price_vs_ma200_pct = round((price - result.ma_200) / result.ma_200 * 100, 1)

    # MA trend signal
    if result.ma_20 and result.ma_50 and result.ma_200:
        if result.ma_5 is not None and result.ma_5 > result.ma_20 > result.ma_50:
            result.ma_signal = "bullish"
            signals.append("MA aligned bullish (MA5 > MA20 > MA50)")
            score += 10
        elif result.ma_5 is not None and result.ma_5 < result.ma_20 < result.ma_50:
            result.ma_signal = "bearish"
            signals.append("MA aligned bearish (MA5 < MA20 < MA50)")
            score -= 10
        else:
            result.ma_signal = "mixed"

    if result.price_vs_ma50_pct is not None:
        if result.price_vs_ma50_pct > 0:
            signals.append(f"Price {result.price_vs_ma50_pct:+.1f}% vs MA50")
        else:
            signals.append(f"Price {result.price_vs_ma50_pct:+.1f}% vs MA50")

    # ── Bollinger Bands (20, 2) ─────────────────────────
    bb_upper, bb_mid, bb_lower = _calc_bollinger(close, period=20, std=2)
    result.bb_upper = bb_upper
    result.bb_middle = bb_mid
    result.bb_lower = bb_lower
    if bb_upper and bb_lower:
        if price >= bb_upper * 0.98:
            result.bb_position = "near_upper"
            signals.append("Near Bollinger upper band (overextended)")
            score -= 5
        elif price <= bb_lower * 1.02:
            result.bb_position = "near_lower"
            signals.append("Near Bollinger lower band (oversold)")
            score += 10
        else:
            result.bb_position = "middle"

    # ── Support / Resistance ────────────────────────────
    result.support_levels = _find_support(close, current_price=price)
    result.resistance_levels = _find_resistance(close, current_price=price)

    # ── Volume Analysis ─────────────────────────────────
    if "volume" in df.columns:
        vol = df["volume"].dropna()
        if len(vol) >= 20:
            result.avg_volume_20d = float(vol.iloc[-20:].mean())
            result.latest_volume = float(vol.iloc[-1]) if len(vol) > 0 else None
            if result.latest_volume and result.avg_volume_20d:
                vol_ratio = result.latest_volume / result.avg_volume_20d
                if vol_ratio > 2.0:
                    result.volume_signal = "high"
                    signals.append(f"Volume {vol_ratio:.1f}x average (abnormal)")
                elif vol_ratio < 0.5:
                    result.volume_signal = "low"
                else:
                    result.volume_signal = "normal"

    # ── Trend Detection ─────────────────────────────────
    result.trend = _detect_trend(close)

    # ── Score + Summary ─────────────────────────────────
    result.score = max(0, min(100, score))
    result.signals = signals

    if result.score >= 70:
        result.summary = "Technical: BULLISH — Strong buy signal"
    elif result.score >= 55:
        result.summary = "Technical: MODERATELY BULLISH — Favorable"
    elif result.score >= 45:
        result.summary = "Technical: NEUTRAL — No clear direction"
    elif result.score >= 30:
        result.summary = "Technical: MODERATELY BEARISH — Caution"
    else:
        result.summary = "Technical: BEARISH — Strong sell signal"

    return result


# ═══════════════════════════════════════════════════════════
# Pure calculation functions (no AI, no guessing)
# ═══════════════════════════════════════════════════════════

def _calc_rsi(series: pd.Series, period: int = 14) -> float | None:
    """Calculate RSI (Relative Strength Index). Wilder's method."""
    if len(series) < period + 1:
        return None

    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = (-delta).where(delta < 0, 0.0)

    avg_gain = gain.iloc[1:period + 1].mean()
    avg_loss = loss.iloc[1:period + 1].mean()

    if avg_loss == 0:
        return 100.0

    # Smoothed
    for i in range(period + 1, len(gain)):
        avg_gain = (avg_gain * (period - 1) + gain.iloc[i]) / period
        avg_loss = (avg_loss * (period - 1) + loss.iloc[i]) / period

    if avg_loss == 0:
        return 100.0

    rs = avg_gain / avg_loss
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return round(float(rsi), 1)


def _calc_macd(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
    """Calculate MACD line, signal line, and histogram."""
    if len(series) < slow + signal:
        return None, None, None

    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line

    return (
        round(float(macd_line.iloc[-1]), 4),
        round(float(signal_line.iloc[-1]), 4),
        round(float(histogram.iloc[-1]), 4),
    )


def _calc_bollinger(series: pd.Series, period: int = 20, std: int = 2):
    """Calculate Bollinger Bands."""
    if len(series) < period:
        return None, None, None

    sma = series.iloc[-period:].mean()
    stdev = series.iloc[-period:].std()
    upper = sma + (stdev * std)
    lower = sma - (stdev * std)
    return round(float(upper), 2), round(float(sma), 2), round(float(lower), 2)


def _find_support(series: pd.Series, n_levels: int = 3, current_price: float | None = None) -> list[float]:
    """Find support levels (must be below current price)."""
    if len(series) < 20:
        return []
    lows = series.iloc[-60:].nsmallest(15).tolist()
    levels = sorted(set(round(x, 2) for x in lows))
    if current_price:
        levels = [l for l in levels if l < current_price]
    return levels[:n_levels]


def _find_resistance(series: pd.Series, n_levels: int = 3, current_price: float | None = None) -> list[float]:
    """Find resistance levels (must be above current price)."""
    if len(series) < 20:
        return []
    highs = series.iloc[-60:].nlargest(15).tolist()
    levels = sorted(set(round(x, 2) for x in highs), reverse=True)
    if current_price:
        levels = [l for l in levels if l > current_price]
    return levels[:n_levels]


def _detect_trend(series: pd.Series) -> str:
    """Detect trend direction using linear regression slope as percentage."""
    if len(series) < 20:
        return "insufficient_data"

    recent = series.iloc[-20:]
    x = range(len(recent))
    slope = _linear_slope(x, recent.tolist())
    avg_price = recent.mean()
    if avg_price > 0:
        pct_slope = (slope / avg_price) * 100  # % change per day
    else:
        pct_slope = 0

    if pct_slope > 0.1:  # 0.1% per day ≈ uptrend
        return "uptrend"
    elif pct_slope < -0.1:
        return "downtrend"
    return "sideways"


def _linear_slope(x, y):
    """Simple linear regression slope."""
    n = len(x)
    sum_x = sum(x)
    sum_y = sum(y)
    sum_xy = sum(xi * yi for xi, yi in zip(x, y))
    sum_xx = sum(xi * xi for xi in x)
    denom = n * sum_xx - sum_x * sum_x
    if denom == 0:
        return 0.0
    return (n * sum_xy - sum_x * sum_y) / denom
