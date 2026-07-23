"""
Comprehensive price API test — runs every price-related function and reports issues.
"""
from __future__ import annotations

import sys
import traceback
from datetime import datetime

import pandas as pd

from py_thaistock import ThaistockClient

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)
pd.set_option("display.max_colwidth", 40)

client = ThaistockClient()

SEPARATOR = "=" * 80


def header(msg: str) -> None:
    print(f"\n{SEPARATOR}")
    print(f"  {msg}")
    print(SEPARATOR)


def safe_run(test_id: int, label: str, fn):
    """Run a test and print the result."""
    header(f"TEST {test_id}: {label}")
    try:
        result = fn()
        if isinstance(result, pd.DataFrame):
            if result.empty:
                print("  [WARN]  Returned EMPTY DataFrame")
                return "WARN_EMPTY"
            print(f"  [OK]    DataFrame shape={result.shape}")
            print(f"  Columns: {list(result.columns)}")
            print(f"  Index name: {result.index.name}")
            print(f"  Dtypes:\n{result.dtypes.to_string()}")
            # Print head
            with pd.option_context("display.max_rows", 5):
                print(f"  Data (head):\n{result.head(3).to_string()}")
            return "OK"
        elif isinstance(result, dict):
            print(f"  [OK]    Dict with {len(result)} keys: {list(result.keys())}")
            for k, v in result.items():
                print(f"    {k}: {v!r}")
            return "OK"
        else:
            print(f"  [OK]    Type={type(result).__name__}, value={result!r}")
            return "OK"
    except Exception as e:
        print(f"  [FAIL]  {type(e).__name__}: {e}")
        traceback.print_exc()
        return "FAIL"


def main():
    results = {}

    # ── TEST 1: Single quote ──────────────────────────────────────────
    def t1():
        return client.price.quote("PTT")

    results[1] = safe_run(1, 'client.price.quote("PTT") — single quote', t1)

    # ── TEST 2: Batch quotes ──────────────────────────────────────────
    def t2():
        return client.price.quotes(
            ["PTT", "SCC", "KBANK", "AOT", "CPALL", "PTTEP", "TRUE", "ADVANC"]
        )

    results[2] = safe_run(
        2,
        'client.price.quotes(["PTT","SCC","KBANK","AOT","CPALL","PTTEP","TRUE","ADVANC"]) — batch',
        t2,
    )

    # ── TEST 3: History (default range) ───────────────────────────────
    def t3():
        return client.price.history("PTT")

    results[3] = safe_run(
        3, 'client.price.history("PTT") — default date range', t3
    )

    # ── TEST 4: Weekly aggregation ────────────────────────────────────
    def t4():
        return client.price.history("PTT", interval="1w")

    results[4] = safe_run(
        4, 'client.price.history("PTT", interval="1w") — weekly', t4
    )

    # ── TEST 5: mai stock (U) ─────────────────────────────────────────
    def t5():
        return client.price.quote("U")

    results[5] = safe_run(5, 'client.price.quote("U") — mai stock', t5)

    # ── TEST 6: Special char stock (PTT-F) ────────────────────────────
    def t6():
        return client.price.quote("PTT-F")

    results[6] = safe_run(
        6, 'client.price.quote("PTT-F") — preferred share', t6
    )

    # ── TEST 7: Column name audit ─────────────────────────────────────
    header("TEST 7: Column Name Audit (English? Self-explanatory?)")
    try:
        df_q = client.price.quote("PTT")
        cols = list(df_q.columns)
        print(f"  Quote columns: {cols}")

        df_h = client.price.history("PTT")
        cols_h = list(df_h.columns)
        print(f"  History columns: {cols_h}")

        # Check for Thai characters or cryptic names
        import re

        issues_cols = []
        for c in cols + cols_h:
            if not all(ord(ch) < 128 for ch in str(c)):
                issues_cols.append(f"Non-ASCII character in column: {c}")
            if c.startswith("_"):
                issues_cols.append(f"Private/underscore-prefixed column: {c}")
            if c.upper() != c.lower() and "_" not in c and len(c) > 1:
                # CamelCase or PascalCase — might be acceptable from API
                pass

        if issues_cols:
            for ic in issues_cols:
                print(f"  [ISSUE] {ic}")
        else:
            print("  [OK] All column names are ASCII and look reasonable.")

        # Aesthetic check: are there None-filled columns?
        for col_name in df_q.columns:
            null_pct = df_q[col_name].isna().mean()
            if null_pct == 1.0:
                print(f"  [NOTE] Column '{col_name}' is 100% null — maybe remove it?")

        results[7] = "OK"
    except Exception as e:
        print(f"  [FAIL] {type(e).__name__}: {e}")
        results[7] = "FAIL"

    # ── SUMMARY ───────────────────────────────────────────────────────
    header("SUMMARY")
    pass_count = sum(1 for v in results.values() if v == "OK")
    fail_count = sum(1 for v in results.values() if v == "FAIL")
    warn_count = sum(1 for v in results.values() if "WARN" in str(v))
    print(f"  Total: {len(results)} tests")
    print(f"  Pass:  {pass_count}")
    print(f"  Fail:  {fail_count}")
    print(f"  Warn:  {warn_count}")
    for tid, status in results.items():
        icon = "PASS" if status == "OK" else ("WARN" if "WARN" in str(status) else "FAIL")
        print(f"  Test {tid}: {icon} ({status})")

    return results


if __name__ == "__main__":
    results = main()
    fail_count = sum(1 for v in results.values() if v == "FAIL")
    if fail_count > 0:
        sys.exit(1)
