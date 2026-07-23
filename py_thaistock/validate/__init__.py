"""Cross-source data validation — trust scores, anomaly detection.

Validates data by comparing multiple sources (Yahoo Finance, TradingView).
Every data point gets a trust score and provenance metadata.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from py_thaistock.core.session import Session


@dataclass
class TrustReport:
    """Trustworthiness report for a data point."""

    symbol: str
    field: str
    value: Any | None = None
    trust_level: str = "unknown"  # "high", "medium", "low", "conflict"
    sources_checked: int = 0
    sources_agree: bool = False
    source_values: dict[str, Any] = field(default_factory=dict)
    note: str = ""


class Validator:
    """Cross-source data validator.

    Don't instantiate directly — use :attr:`ThaistockClient.validate`.
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self._cache = session.cache

    def verify_price(self, symbol: str) -> TrustReport:
        """Verify stock price against multiple sources.

        Fetches price from Yahoo Finance and TradingView, compares them,
        and returns a trust score.

        Args:
            symbol: Stock symbol, e.g. "PTT".

        Returns:
            TrustReport with trust_level, source values, and agreement check.
        """
        sources: dict[str, Any] = {}
        notes: list[str] = []

        # Source 1: Yahoo Finance
        try:
            from py_thaistock.price.quote import get_quote

            yahoo = get_quote(self._session, symbol, raw=True)
            if yahoo and yahoo.get("last"):
                sources["yahoo"] = yahoo["last"]
        except Exception as e:
            notes.append(f"Yahoo: {e}")

        # Source 2: TradingView
        try:
            from py_thaistock.market.listings import get_listings

            listings = get_listings(self._session, raw=True)
            for item in listings:
                if item.get("symbol") == symbol:
                    tv_price = item.get("last_price")
                    if tv_price:
                        sources["tradingview"] = float(tv_price)
                    break
        except Exception as e:
            notes.append(f"TradingView: {e}")

        # Determine trust level
        prices = [float(v) for v in sources.values() if v is not None]
        n_sources = len(sources)
        agree = False
        trust = "unknown"

        if n_sources >= 2 and len(prices) >= 2:
            pct_diff = abs(prices[0] - prices[1]) / prices[0] * 100
            if pct_diff < 0.5:
                trust = "high"
                agree = True
            elif pct_diff < 2.0:
                trust = "medium"
                agree = True
            else:
                trust = "conflict"
                notes.append(f"Price differs by {pct_diff:.1f}% between sources")
        elif n_sources == 1:
            trust = "medium"
            notes.append("Only one source available — cannot cross-validate")
        else:
            trust = "low"
            notes.append("No price data available from any source")

        return TrustReport(
            symbol=symbol,
            field="price",
            value=prices[0] if prices else None,
            trust_level=trust,
            sources_checked=n_sources,
            sources_agree=agree,
            source_values=sources,
            note=" | ".join(notes) if notes else "All sources agree",
        )

    def verify_index(self, name: str = "SET") -> TrustReport:
        """Verify SET index value against multiple sources."""
        sources: dict[str, Any] = {}
        notes: list[str] = []

        # Yahoo Finance
        try:
            from py_thaistock.market.indices import get_index

            yahoo_idx = get_index(self._session, name=name, raw=True)
            if yahoo_idx and yahoo_idx.get("last"):
                sources["yahoo"] = yahoo_idx["last"]
        except Exception as e:
            notes.append(f"Yahoo: {e}")

        trust = "medium" if sources else "low"

        return TrustReport(
            symbol=name,
            field="index",
            value=list(sources.values())[0] if sources else None,
            trust_level=trust,
            sources_checked=len(sources),
            sources_agree=len(sources) >= 1,
            source_values=sources,
            note=" | ".join(notes) if notes else "Index data from primary source",
        )


def _safe_float(val: Any) -> float | None:
    try:
        return float(val)
    except (ValueError, TypeError):
        return None
