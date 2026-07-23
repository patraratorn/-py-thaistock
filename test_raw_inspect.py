"""Inspect raw Yahoo Finance API response to understand data quality issues."""
from __future__ import annotations

import json
import httpx

YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart"

def fetch_raw(symbol: str):
    yahoo_sym = f"{symbol}.BK"
    # Try to get crumb
    crumb = None
    try:
        r = httpx.get("https://query2.finance.yahoo.com/v1/test/getcrumb", timeout=10)
        if r.status_code == 200 and r.text.strip():
            c = r.text.strip()
            if not c.startswith("{") and len(c) < 50:
                crumb = c
    except Exception:
        pass

    url = f"{YAHOO_CHART_URL}/{yahoo_sym}?interval=1d&range=5d"
    if crumb:
        url += f"&crumb={crumb}"
    r = httpx.get(url, timeout=30)
    if r.status_code != 200:
        print(f"HTTP {r.status_code} for {symbol}")
        return None
    data = r.json()
    chart = data.get("chart", {})
    results = chart.get("result", [])
    if not results:
        print(f"No results for {symbol}")
        return None
    return results[0]


def inspect_meta(symbol: str):
    result = fetch_raw(symbol)
    if not result:
        return
    meta = result["meta"]
    print(f"\n{'='*60}")
    print(f"  RAW META for {symbol}")
    print(f"{'='*60}")
    # Print ALL meta keys and values
    for k, v in sorted(meta.items()):
        print(f"  {k}: {v!r}")

    # Check for regularMarketTime
    rm_time = meta.get("regularMarketTime")
    if rm_time:
        from datetime import datetime
        print(f"  → regularMarketTime as datetime: {datetime.fromtimestamp(rm_time)}")

    # Check currentTradingPeriod
    ctp = meta.get("currentTradingPeriod", {})
    if ctp:
        print(f"  currentTradingPeriod: {json.dumps(ctp, indent=2)}")


def main():
    for sym in ["PTT", "PTT-F", "SCC", "KBANK", "U"]:
        try:
            inspect_meta(sym)
        except Exception as e:
            print(f"Error inspecting {sym}: {e}")

if __name__ == "__main__":
    main()
