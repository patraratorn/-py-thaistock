"""Thai-language API wrapper — ใช้ py-thaistock เป็นภาษาไทยได้.

Usage::

    from py_thaistock.thai import ThaiClient

    c = ThaiClient()
    c.ราคา.ล่าสุด("PTT")          # → DataFrame
    c.ราคา.ย้อนหลัง("PTT")        # → OHLCV
    c.ตลาด.ดัชนี("SET")            # → SET Index
    c.ตลาด.รายชื่อหุ้น()           # → Listings
    c.ปันผล.ประวัติ("PTT")         # → Dividend history
    c.คัดกรอง.หุ้นปริมาณสูงสุด(10) # → Top volume
    c.คัดกรอง.หุ้นขึ้นมากสุด(10)   # → Top gainers
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from py_thaistock.core.client import ThaistockClient

if TYPE_CHECKING:
    from py_thaistock.core.session import Session


class ราคา:
    """ข้อมูลราคาหุ้น — ราคาล่าสุด และราคาย้อนหลัง"""

    def __init__(self, client: ThaistockClient) -> None:
        self._client = client

    def ล่าสุด(self, symbol: str) -> pd.DataFrame | dict:
        """ดูราคาล่าสุดของหุ้น

        Args:
            symbol: สัญลักษณ์หุ้น เช่น ``"PTT"``, ``"KBANK"``

        Returns:
            DataFrame แสดงราคาล่าสุด, ราคาเปิด, สูงสุด, ต่ำสุด, ปริมาณ, %เปลี่ยนแปลง
        """
        return self._client.price.quote(symbol)

    def หลายตัว(self, symbols: list[str]) -> pd.DataFrame:
        """ดูราคาล่าสุดของหลายหุ้นพร้อมกัน

        Args:
            symbols: รายชื่อหุ้น เช่น ``["PTT", "SCC", "KBANK"]``
        """
        return self._client.price.quotes(symbols)

    def ย้อนหลัง(
        self, symbol: str, เริ่ม: str | None = None, ถึง: str | None = None
    ) -> pd.DataFrame:
        """ดูราคาย้อนหลัง OHLCV

        Args:
            symbol: สัญลักษณ์หุ้น เช่น ``"PTT"``
            เริ่ม: วันที่เริ่ม ``"2024-01-01"``
            ถึง: วันที่สิ้นสุด ``"2024-12-31"``
        """
        return self._client.price.history(symbol, start=เริ่ม, end=ถึง)

    def สรุป(self, symbol: str) -> str:
        """สรุปข้อมูลราคาแบบอ่านง่าย

        Args:
            symbol: สัญลักษณ์หุ้น

        Returns:
            ข้อความสรุป เช่น "PTT: 39.25 บาท +1.29% | สูงสุด 40.00 ต่ำสุด 39.00 | ปริมาณ 158M"
        """
        q = self._client.price.quote(symbol)
        if q is None or len(q) == 0:
            return f"{symbol}: ไม่พบข้อมูล"
        row = q.iloc[0]
        return (
            f"{symbol}: {row.get('last', '-')} {row.get('currency', 'THB')}"
            f" | เปลี่ยนแปลง {row.get('change', 0):+.2f} ({row.get('percent_change', 0):+.2f}%)"
            f" | สูงสุด {row.get('high', '-')} ต่ำสุด {row.get('low', '-')}"
            f" | ปริมาณซื้อขาย {row.get('volume', 0):,.0f} หุ้น"
        )


class ตลาด:
    """ข้อมูลตลาด — ดัชนี, รายชื่อหลักทรัพย์"""

    def __init__(self, client: ThaistockClient) -> None:
        self._client = client

    def ดัชนี(self, name: str = "SET") -> pd.DataFrame:
        """ดูค่าดัชนี SET, SET50, SET100, mai

        Args:
            name: ชื่อดัชนี (SET, SET50, SET100, mai, sSET)
        """
        return self._client.market.index(name)

    def ดัชนีทั้งหมด(self) -> pd.DataFrame:
        """ดูค่าดัชนีทั้งหมดพร้อมกัน"""
        return self._client.market.indices()

    def รายชื่อหุ้น(self, ตลาด: str | None = None) -> pd.DataFrame:
        """ดูรายชื่อหุ้นทั้งหมดในตลาด

        Args:
            ตลาด: ``"SET"`` หรือ ``"mai"``
        """
        return self._client.market.listings(market=ตลาด)

    def สรุปตลาด(self) -> str:
        """สรุปภาพรวมตลาดวันนี้"""
        try:
            idx = self._client.market.index("SET")
            row = idx.iloc[0]
            status = "[UP]" if (row.get("change") or 0) > 0 else "[DOWN]"
            return (
                f"{status} SET: {row.get('last', '-'):,.2f} จุด "
                f"| {row.get('change', 0):+.2f} ({row.get('percent_change', 0):+.2f}%) "
                f"| สูงสุด {row.get('high', '-')} ต่ำสุด {row.get('low', '-')}"
            )
        except Exception:
            return "ไม่สามารถดึงข้อมูล SET Index ได้"


class ปันผล:
    """ข้อมูลเงินปันผล"""

    def __init__(self, client: ThaistockClient) -> None:
        self._client = client

    def ประวัติ(self, symbol: str) -> pd.DataFrame:
        """ดูประวัติการจ่ายเงินปันผล

        Args:
            symbol: สัญลักษณ์หุ้น เช่น ``"PTT"``
        """
        return self._client.dividend.history(symbol)


class คัดกรอง:
    """เครื่องมือคัดกรองหุ้น"""

    def __init__(self, client: ThaistockClient) -> None:
        self._client = client

    def หุ้นปริมาณสูงสุด(self, n: int = 10) -> pd.DataFrame:
        """หาหุ้นที่มีปริมาณซื้อขายสูงสุด"""
        return self._client.screener.top_volume(n)

    def หุ้นขึ้นมากสุด(self, n: int = 10) -> pd.DataFrame:
        """หาหุ้นที่ขึ้นมากที่สุด (%เปลี่ยนแปลง)"""
        return self._client.screener.top_gainers(n)

    def หุ้นลงมากสุด(self, n: int = 10) -> pd.DataFrame:
        """หาหุ้นที่ลงมากที่สุด (%เปลี่ยนแปลง)"""
        return self._client.screener.top_losers(n)

    def หุ้นปันผลสูง(self, ผลตอบแทนขั้นต่ำ: float = 3.0) -> pd.DataFrame:
        """คัดกรองหุ้นปันผลสูง

        Args:
            ผลตอบแทนขั้นต่ำ: อัตราผลตอบแทนขั้นต่ำ (%)
        """
        return self._client.screener.high_dividend(min_yield=ผลตอบแทนขั้นต่ำ)


class ThaiClient:
    """Client สำหรับใช้งาน py-thaistock เป็นภาษาไทย

    Usage::

        from py_thaistock.thai import ThaiClient

        c = ThaiClient()
        c.ราคา.ล่าสุด("PTT")
        c.ราคา.สรุป("PTT")
        c.ตลาด.สรุปตลาด()
        c.คัดกรอง.หุ้นขึ้นมากสุด(10)
    """

    def __init__(self, **kwargs) -> None:
        self._client = ThaistockClient(**kwargs)
        self._ราคา: ราคา | None = None
        self._ตลาด: ตลาด | None = None
        self._ปันผล: ปันผล | None = None
        self._คัดกรอง: คัดกรอง | None = None

    @property
    def ราคา(self) -> ราคา:
        if self._ราคา is None:
            self._ราคา = ราคา(self._client)
        return self._ราคา

    @property
    def ตลาด(self) -> ตลาด:
        if self._ตลาด is None:
            self._ตลาด = ตลาด(self._client)
        return self._ตลาด

    @property
    def ปันผล(self) -> ปันผล:
        if self._ปันผล is None:
            self._ปันผล = ปันผล(self._client)
        return self._ปันผล

    @property
    def คัดกรอง(self) -> คัดกรอง:
        if self._คัดกรอง is None:
            self._คัดกรอง = คัดกรอง(self._client)
        return self._คัดกรอง

    def close(self) -> None:
        self._client.close()


# Convenience: expose Thai classes at package level
__all__ = [
    "ThaiClient",
    "ราคา",
    "ตลาด",
    "ปันผล",
    "คัดกรอง",
]
