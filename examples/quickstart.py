"""
py-thaistock Quickstart Example
================================
A quick tour of the library's main features.
"""

from py_thaistock import ThaistockClient


def main():
    print("=" * 60)
    print("  py-thaistock — Thai Stock Market Data Library")
    print("=" * 60)
    print()

    # Initialize client
    client = ThaistockClient()

    # ── Market ──────────────────────────────────────────
    print("📊 Market Data")
    print("-" * 40)

    # List all SET-listed companies
    print("Fetching stock listings...")
    try:
        listings = client.market.listings(market="SET")
        print(f"  Found {len(listings)} listed securities on SET")
        print(f"  Top 5 by symbol:")
        print(listings.head(5)[["name", "sector"]])
    except Exception as e:
        print(f"  ⚠ Could not fetch listings: {e}")

    print()

    # SET Index
    print("Fetching SET Index...")
    try:
        idx = client.market.index("SET")
        print(f"  SET Index: {idx.to_dict()}")
    except Exception as e:
        print(f"  ⚠ Could not fetch index: {e}")

    print()

    # ── Price ───────────────────────────────────────────
    print("💰 Price Data")
    print("-" * 40)

    # Real-time quote
    print("Fetching PTT quote...")
    try:
        quote = client.price.quote("PTT")
        print(f"  PTT Last Price: {quote['last'].values[0] if 'last' in quote.columns else 'N/A'}")
        print(quote)
    except Exception as e:
        print(f"  ⚠ Could not fetch quote: {e}")

    print()

    # Historical OHLCV
    print("Fetching PTT historical data (last 30 days)...")
    try:
        hist = client.price.history("PTT", start="2024-06-01", end="2024-07-01")
        print(f"  {len(hist)} trading days")
        print(hist.head())
    except Exception as e:
        print(f"  ⚠ Could not fetch history: {e}")

    print()

    # ── Fundamental ─────────────────────────────────────
    print("📈 Fundamental Data")
    print("-" * 40)

    print("Fetching PTT company profile...")
    try:
        profile = client.fundamental.profile("PTT")
        print(profile)
    except Exception as e:
        print(f"  ⚠ Could not fetch profile: {e}")

    print()

    # ── Dividend ────────────────────────────────────────
    print("💸 Dividend Data")
    print("-" * 40)

    print("Fetching PTT dividend history...")
    try:
        div = client.dividend.history("PTT")
        print(f"  {len(div)} dividend payments found")
        print(div.head())
    except Exception as e:
        print(f"  ⚠ Could not fetch dividends: {e}")

    print()
    print("=" * 60)
    print("  Done! Explore more at https://github.com/pythaistock/py-thaistock")
    print("=" * 60)

    client.close()


if __name__ == "__main__":
    main()
