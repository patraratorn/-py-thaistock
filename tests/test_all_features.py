"""Comprehensive end-to-end tests for every py-thaistock feature."""

from __future__ import annotations

import pandas as pd
import pytest
from py_thaistock import ThaistockClient
from py_thaistock.thai import ThaiClient


@pytest.fixture(scope="module")
def client():
    c = ThaistockClient(timeout=30)
    yield c
    c.close()


# ═══════════════════════════════════════════════════════════
# 1. PRICE MODULE
# ═══════════════════════════════════════════════════════════

class TestPrice:
    def test_quote_single(self, client):
        df = client.price.quote("PTT")
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 1
        assert "last" in df.columns
        assert df["last"].iloc[0] is not None

    def test_quote_fields(self, client):
        df = client.price.quote("PTT")
        required = ["last", "open", "high", "low", "volume", "change", "percent_change"]
        for col in required:
            assert col in df.columns, f"Missing column: {col}"

    def test_quotes_batch(self, client):
        df = client.price.quotes(["PTT", "SCC", "KBANK", "AOT", "CPALL"])
        assert len(df) == 5

    def test_history(self, client):
        df = client.price.history("PTT")
        assert len(df) > 0
        for col in ["open", "high", "low", "close", "volume"]:
            assert col in df.columns, f"Missing column: {col}"

    def test_invalid_symbol(self, client):
        from py_thaistock.core.exceptions import InvalidSymbolError

        with pytest.raises(InvalidSymbolError):
            client.price.quote("ZZZINVALIDZZZ")

    def test_raw_mode(self, client):
        d = client.price.quote("PTT", raw=True)
        assert isinstance(d, dict)

        l = client.price.quotes(["PTT", "SCC"], raw=True)
        assert isinstance(l, list)

    def test_case_insensitive(self, client):
        df1 = client.price.quote("ptt")
        df2 = client.price.quote("PTT")
        assert df1["last"].iloc[0] == df2["last"].iloc[0]

    def test_whitespace_handling(self, client):
        df = client.price.quote("  ptt  ")
        assert len(df) == 1


# ═══════════════════════════════════════════════════════════
# 2. MARKET MODULE
# ═══════════════════════════════════════════════════════════

class TestMarket:
    def test_index_set(self, client):
        df = client.market.index("SET")
        assert len(df) > 0
        assert df["last"].iloc[0] is not None
        assert df["change"].iloc[0] is not None

    def test_index_all(self, client):
        df = client.market.indices()
        assert len(df) >= 2  # At least SET and SET50

    def test_listings(self, client):
        df = client.market.listings()
        assert len(df) > 100  # Thousands of securities
        assert "name" in df.columns

    def test_listings_raw(self, client):
        result = client.market.listings(raw=True)
        assert isinstance(result, list)
        assert len(result) > 100

    def test_listings_market_filter(self, client):
        # TradingView groups all Thai stocks under "thailand"
        # Verify that listing works regardless of filter
        df_all = client.market.listings()
        assert len(df_all) > 100
        # Filter by market should return same (TradingView limitation)
        df_set = client.market.listings(market="SET")
        assert len(df_set) > 100  # Returns all Thai stocks


# ═══════════════════════════════════════════════════════════
# 3. FUNDAMENTAL MODULE
# ═══════════════════════════════════════════════════════════

class TestFundamental:
    def test_profile(self, client):
        df = client.fundamental.profile("PTT")
        assert len(df) > 0
        assert "name" in df.columns
        assert "exchange" in df.columns

    def test_ratios(self, client):
        df = client.fundamental.ratios("PTT")
        assert len(df) > 0
        assert "trailing_pe" in df.columns
        assert "beta" in df.columns


# ═══════════════════════════════════════════════════════════
# 4. DIVIDEND MODULE
# ═══════════════════════════════════════════════════════════

class TestDividend:
    def test_history(self, client):
        result = client.dividend.history("PTT")
        # Can be empty if no dividend data, but should not crash
        assert result is not None


# ═══════════════════════════════════════════════════════════
# 5. CALENDAR MODULE
# ═══════════════════════════════════════════════════════════

class TestCalendar:
    def test_is_market_open(self, client):
        result = client.calendar.is_market_open()
        assert isinstance(result, bool)

    def test_next_open(self, client):
        dt = client.calendar.next_open()
        assert dt is not None

    def test_smart_cache_ttl(self, client):
        ttl = client.calendar.smart_cache_ttl()
        assert isinstance(ttl, int)
        assert ttl > 0

    def test_get_holidays(self, client):
        holidays = client.calendar.get_holidays(2026)
        assert isinstance(holidays, list)
        # Should have Thai new year, Songkran, etc.
        assert len(holidays) >= 10

    def test_trading_sessions(self, client):
        morning = client.calendar.morning_session
        assert isinstance(morning, tuple)
        assert len(morning) == 2


# ═══════════════════════════════════════════════════════════
# 6. SCREENER MODULE
# ═══════════════════════════════════════════════════════════

class TestScreener:
    def test_top_gainers(self, client):
        df = client.screener.top_gainers(3)
        assert df is not None

    def test_top_volume(self, client):
        df = client.screener.top_volume(3)
        assert df is not None

    def test_top_losers(self, client):
        df = client.screener.top_losers(3)
        assert df is not None


# ═══════════════════════════════════════════════════════════
# 7. THAI API
# ═══════════════════════════════════════════════════════════

class TestThaiAPI:
    def test_quote_summary(self):
        tc = ThaiClient()
        try:
            s = tc.ราคา.สรุป("PTT")
            assert "PTT" in s
            assert "THB" in s or "บาท" in s
        finally:
            tc.close()

    def test_market_summary(self):
        tc = ThaiClient()
        try:
            s = tc.ตลาด.สรุปตลาด()
            assert "SET" in s
        finally:
            tc.close()

    def test_listings(self):
        tc = ThaiClient()
        try:
            df = tc.ตลาด.รายชื่อหุ้น()
            assert df is not None
        finally:
            tc.close()


# ═══════════════════════════════════════════════════════════
# 8. ANALYZE ENGINE
# ═══════════════════════════════════════════════════════════

class TestAnalyze:
    def test_full_analysis(self, client):
        r = client.analyze("PTT")
        assert r is not None
        assert r.recommendation in ["STRONG BUY", "BUY", "HOLD", "SELL", "STRONG SELL"]
        assert 0 <= r.overall_score <= 100
        assert len(r.display) > 100
        assert r.target_price is not None
        assert r.stop_loss is not None

    def test_quick_mode(self, client):
        s = client.analyze.quick("PTT")
        assert "PTT" in s
        assert "/100" in s

    def test_technical_only(self, client):
        t = client.analyze.technical("PTT")
        assert t is not None
        assert t.rsi is not None or t.summary == "Not enough data (need 20+ trading days)"

    def test_fundamental_only(self, client):
        f = client.analyze.fundamental("PTT")
        assert f is not None

    def test_multiple_stocks(self, client):
        for sym in ["PTT", "SCC", "KBANK"]:
            r = client.analyze.quick(sym)
            assert sym in r


# ═══════════════════════════════════════════════════════════
# 9. CACHING + CLIENT
# ═══════════════════════════════════════════════════════════

class TestCache:
    def test_clear_cache(self, client):
        client.clear_cache()
        assert client.cache_size >= 0

    def test_context_manager(self):
        with ThaistockClient(timeout=10) as c:
            assert c.price is not None
