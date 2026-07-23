"""
py-thaistock Quickstart Example
================================
A quick tour of the library's main features.
"""

import sys
import os
from py_thaistock import ThaistockClient

# Fix Windows console encoding for Thai characters
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def main():
    print("=" * 60)
    print("  py-thaistock -- Thai Stock Market Data Library")
    print("=" * 60)
    print()

    # Initialize client
    client = ThaistockClient()

    # ---- Market ----------------------------------------
    print("[Market Data]")
    print("-" * 40)

    # List SET-listed companies
    print("Fetching stock listings...")
    try:
        listings = client.market.listings()
        print(f"  Found {len(listings)} listed securities from TradingView")
        if len(listings) > 0:
            print(f"  First 5 entries:")
            cols = [c for c in ["name", "market", "sector", "last_price"] if c in listings.columns]
            print(listings.head(5)[cols])
    except Exception as e:
        print(f"  [!] Could not fetch listings: {e}")

    print()

    # SET Index
    print("Fetching SET Index...")
    try:
        idx = client.market.index("SET")
        print(f"  SET Index: {idx['last'].values[0]:,.2f}")
        print(f"  Change: {idx['change'].values[0]:+.2f} ({idx['percent_change'].values[0]:+.2f}%)")
    except Exception as e:
        print(f"  [!] Could not fetch index: {e}")

    print()

    # ---- Price -----------------------------------------
    print("[Price Data]")
    print("-" * 40)

    # Real-time quote
    print("Fetching PTT quote...")
    try:
        quote = client.price.quote("PTT")
        p = quote.iloc[0]
        print(f"  PTT: {p['last']} {p['currency']} | Change: {p['change']:+.2f} ({p['percent_change']:+.2f}%)")
        print(f"  Day Range: {p['low']} - {p['high']} | Volume: {p['volume']:,.0f}")
        print(f"  52-Week Range: {p['fifty_two_week_low']} - {p['fifty_two_week_high']}")
    except Exception as e:
        print(f"  [!] Could not fetch quote: {e}")

    print()

    # Multiple quotes
    print("Fetching top 5 stock quotes...")
    try:
        quotes = client.price.quotes(["PTT", "SCC", "KBANK", "AOT", "CPALL"])
        print(quotes[["last", "change", "percent_change", "volume"]].to_string())
    except Exception as e:
        print(f"  [!] Could not fetch quotes: {e}")

    print()

    # Historical OHLCV
    print("Fetching PTT historical data (last 30 days)...")
    try:
        hist = client.price.history("PTT", start="2026-06-23", end="2026-07-23")
        print(f"  {len(hist)} trading days retrieved")
        if len(hist) > 0:
            print(f"  Recent close: {hist['close'].iloc[-1]:,.2f}")
            print(f"  Period high: {hist['high'].max():,.2f}")
            print(f"  Period low: {hist['low'].min():,.2f}")
            print(f"  Avg volume: {hist['volume'].mean():,.0f}")
    except Exception as e:
        print(f"  [!] Could not fetch history: {e}")

    print()

    # ---- Fundamental -----------------------------------
    print("[Fundamental Data]")
    print("-" * 40)

    print("Fetching PTT company profile...")
    try:
        profile = client.fundamental.profile("PTT")
        print(profile)
    except Exception as e:
        print(f"  [!] Could not fetch profile: {e}")

    print()

    # ---- Dividend --------------------------------------
    print("[Dividend Data]")
    print("-" * 40)

    print("Fetching PTT dividend history...")
    try:
        div = client.dividend.history("PTT")
        print(f"  {len(div)} dividend payments found")
        if len(div) > 0:
            print(div.head())
    except Exception as e:
        print(f"  [!] Could not fetch dividends: {e}")

    print()
    print("=" * 60)
    print("  Done! Explore more at https://github.com/pythaistock/py-thaistock")
    print("=" * 60)

    client.close()


if __name__ == "__main__":
    main()
