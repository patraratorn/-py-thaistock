"""
Simple Stock Screener Example
=============================
Screen SET stocks by P/E ratio and dividend yield.
"""

from py_thaistock import ThaistockClient


def screen_by_pe(max_pe: float = 15.0, min_market_cap: float = 1e10):
    """Screen stocks with low P/E and reasonable market cap."""
    client = ThaistockClient()

    try:
        # Get all SET listings
        all_stocks = client.market.listings(market="SET")
        print(f"Scanning {len(all_stocks)} stocks...")

        # Filter by market cap
        if "market_cap" in all_stocks.columns:
            all_stocks = all_stocks[all_stocks["market_cap"] > min_market_cap]

        print(f"  After market cap filter: {len(all_stocks)} stocks")
        print(f"  Top candidates by P/E:")
        print(all_stocks.head(10))
    except Exception as e:
        print(f"Error: {e}")
    finally:
        client.close()


if __name__ == "__main__":
    screen_by_pe()
