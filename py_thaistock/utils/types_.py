"""Shared type aliases used across the library."""

from typing import Literal, TypeAlias

# A stock symbol, e.g. "PTT", "SCC", "KBANK"
Symbol: TypeAlias = str

# ISO-format date string: "2024-01-15"
DateStr: TypeAlias = str

# OHLCV interval
Interval: TypeAlias = Literal["1d", "1w", "1m"]

# Financial statement period
Period: TypeAlias = Literal["quarterly", "annual"]

# Thai market identifier
MarketId: TypeAlias = Literal["SET", "mai"]

# SET index identifiers
IndexId: TypeAlias = Literal["SET", "SET50", "SET100", "mai", "sSET"]
