"""Stock Analysis Engine — Technical + Fundamental = BUY / SELL / HOLD.

Usage::

    from py_thaistock import ThaistockClient

    client = ThaistockClient()
    result = client.analyze("PTT")
    print(result.display)  # Formatted analysis report
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from py_thaistock.analyze.consensus import AnalysisResult, analyze as _analyze

if TYPE_CHECKING:
    from py_thaistock.core.session import Session


class Analyze:
    """Full stock analysis — combines technical and fundamental.

    Don't instantiate directly — use :attr:`ThaistockClient.analyze`.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def __call__(
        self,
        symbol: str,
        weight_technical: float = 0.45,
        weight_fundamental: float = 0.35,
        weight_risk: float = 0.20,
    ) -> AnalysisResult:
        """Analyze a stock and return BUY / SELL / HOLD recommendation.

        Args:
            symbol: Stock symbol, e.g. ``"PTT"``.
            weight_technical: Technical analysis weight (default 0.45).
            weight_fundamental: Fundamental analysis weight (default 0.35).
            weight_risk: Risk factor weight (default 0.20).

        Returns:
            AnalysisResult with scores, reasons, targets, and formatted display.

        Example::

            result = client.analyze("PTT")
            print(result.display)
            # → Full report with recommendation, scores, targets
            print(result.recommendation)
            # → "BUY", "SELL", or "HOLD"
        """
        return _analyze(
            self._session,
            symbol,
            weight_technical=weight_technical,
            weight_fundamental=weight_fundamental,
            weight_risk=weight_risk,
        )

    def technical(self, symbol: str):
        """Technical analysis only."""
        from py_thaistock.analyze.technical import analyze_technical

        return analyze_technical(self._session, symbol)

    def fundamental(self, symbol: str):
        """Fundamental analysis only."""
        from py_thaistock.analyze.fundamental import analyze_fundamental

        return analyze_fundamental(self._session, symbol)

    def quick(self, symbol: str) -> str:
        """Quick one-line summary — Thai language.

        Example:
            "PTT 39.25 | Tech: Bullish 65 | Fund: Undervalued 72 → BUY (78/100)"
        """
        r = self(symbol)
        rec_map = {
            "STRONG BUY": "ซื้อ", "BUY": "ซื้อ",
            "HOLD": "ถือ", "SELL": "ขาย", "STRONG SELL": "ขาย"
        }
        thai_rec = rec_map.get(r.recommendation, r.recommendation)
        return (
            f"{r.symbol} {r.price:.2f} | "
            f"เทคนิค: {r.technical_score} | "
            f"พื้นฐาน: {r.fundamental_score} → "
            f"{thai_rec} ({r.overall_score}/100)"
        )


__all__ = ["Analyze", "AnalysisResult"]
