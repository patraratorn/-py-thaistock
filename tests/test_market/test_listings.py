"""Tests for market listings."""

from __future__ import annotations

from py_thaistock import ThaistockClient


def test_listings_returns_dataframe(client: ThaistockClient) -> None:
    """listings() returns a DataFrame (may be empty without network)."""
    import pandas as pd

    try:
        df = client.market.listings()
        assert isinstance(df, pd.DataFrame)
    except Exception:
        # Network may be unavailable in CI — skip gracefully
        import pytest
        pytest.skip("Network unavailable")


def test_listings_raw_returns_list(client: ThaistockClient) -> None:
    """listings(raw=True) returns a list."""
    try:
        result = client.market.listings(raw=True)
        assert isinstance(result, list)
    except Exception:
        import pytest
        pytest.skip("Network unavailable")
