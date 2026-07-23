"""Test fundamental and dividend modules — report which fields have data vs None."""
from __future__ import annotations

import sys
import json

from py_thaistock import ThaistockClient

client = ThaistockClient(timeout=60)

# ──────────────────────────────────────────────────────────────
# 1. profile("PTT") — raw dict
# ──────────────────────────────────────────────────────────────
print("=" * 72)
print("1) client.fundamental.profile('PTT', raw=True)")
print("=" * 72)

try:
    profile_raw = client.fundamental.profile("PTT", raw=True)
    if isinstance(profile_raw, dict):
        populated = {k: v for k, v in profile_raw.items() if v is not None and v != "" and v != {}}
        null_fields = [k for k, v in profile_raw.items() if v is None or v == "" or v == {}]
        print(f"\nTotal fields: {len(profile_raw)}")
        print(f"Fields with data: {len(populated)}")
        print(f"Fields None/empty: {len(null_fields)}")
        print("\n--- FIELDS WITH ACTUAL DATA ---")
        for k, v in sorted(populated.items()):
            print(f"  {k}: {v}")
        print("\n--- FIELDS THAT ARE None/EMPTY ---")
        for k in sorted(null_fields):
            print(f"  {k}")
    else:
        print(f"Unexpected return type: {type(profile_raw)}")
        print(profile_raw)
except Exception as e:
    print(f"ERROR: {type(e).__name__}: {e}")

# ──────────────────────────────────────────────────────────────
# 2. ratios("PTT") — raw dict
# ──────────────────────────────────────────────────────────────
print("\n" + "=" * 72)
print("2) client.fundamental.ratios('PTT', raw=True)")
print("=" * 72)

try:
    ratios_raw = client.fundamental.ratios("PTT", raw=True)
    if isinstance(ratios_raw, dict):
        populated = {k: v for k, v in ratios_raw.items() if v is not None and v != "" and v != {}}
        null_fields = [k for k, v in ratios_raw.items() if v is None or v == "" or v == {}]
        print(f"\nTotal fields: {len(ratios_raw)}")
        print(f"Fields with data: {len(populated)}")
        print(f"Fields None/empty: {len(null_fields)}")
        print("\n--- FIELDS WITH ACTUAL DATA ---")
        for k, v in sorted(populated.items()):
            print(f"  {k}: {v}")
        print("\n--- FIELDS THAT ARE None/EMPTY ---")
        for k in sorted(null_fields):
            print(f"  {k}")
    else:
        print(f"Unexpected return type: {type(ratios_raw)}")
        print(ratios_raw)
except Exception as e:
    print(f"ERROR: {type(e).__name__}: {e}")

# ──────────────────────────────────────────────────────────────
# 3. income_statement("PTT") — DataFrame
# ──────────────────────────────────────────────────────────────
print("\n" + "=" * 72)
print("3) client.fundamental.income_statement('PTT')")
print("=" * 72)

try:
    inc_stmt = client.fundamental.income_statement("PTT")
    print(f"\nType: {type(inc_stmt).__name__}")
    if hasattr(inc_stmt, 'empty') and inc_stmt.empty:
        print("DataFrame is EMPTY — no income statement data returned")
    elif hasattr(inc_stmt, 'shape'):
        print(f"Shape: {inc_stmt.shape}")
        print(f"Columns: {list(inc_stmt.columns)}")
        print(f"\nFirst 5 rows:")
        print(inc_stmt.head(5).to_string())
    else:
        print("Unknown format:")
        print(inc_stmt)
except Exception as e:
    print(f"ERROR: {type(e).__name__}: {e}")

# ──────────────────────────────────────────────────────────────
# 4. dividend.history("PTT") — DataFrame
# ──────────────────────────────────────────────────────────────
print("\n" + "=" * 72)
print("4) client.dividend.history('PTT')")
print("=" * 72)

try:
    div_hist = client.dividend.history("PTT")
    print(f"\nType: {type(div_hist).__name__}")
    if hasattr(div_hist, 'empty') and div_hist.empty:
        print("DataFrame is EMPTY — no dividend history returned")
    elif hasattr(div_hist, 'shape'):
        print(f"Shape: {div_hist.shape}")
        print(f"Columns: {list(div_hist.columns)}")
        print(f"\nAll data:")
        print(div_hist.to_string())
    else:
        print("Unknown format:")
        print(div_hist)

    # Also show raw to see everything
    print("\n--- RAW duplicates check ---")
    div_raw = client.dividend.history("PTT", raw=True)
    if isinstance(div_raw, list):
        print(f"Raw records: {len(div_raw)}")
        for rec in div_raw:
            print(f"  {rec}")
    elif isinstance(div_raw, dict):
        populated = {k: v for k, v in div_raw.items() if v is not None}
        null_fields = [k for k, v in div_raw.items() if v is None]
        print(f"Raw dict fields with data: {len(populated)}")
        for k, v in sorted(populated.items()):
            print(f"  {k}: {v}")
        print(f"Raw dict fields None: {null_fields}")
except Exception as e:
    print(f"ERROR: {type(e).__name__}: {e}")

# ──────────────────────────────────────────────────────────────
# 5. dividend.upcoming() — DataFrame
# ──────────────────────────────────────────────────────────────
print("\n" + "=" * 72)
print("5) client.dividend.upcoming()")
print("=" * 72)

try:
    upcoming = client.dividend.upcoming()
    print(f"\nType: {type(upcoming).__name__}")
    if hasattr(upcoming, 'empty') and upcoming.empty:
        print("DataFrame is EMPTY — no upcoming dividend data (not yet implemented per source code)")
    elif hasattr(upcoming, 'shape'):
        print(f"Shape: {upcoming.shape}")
        print(f"Columns: {list(upcoming.columns)}")
        print(upcoming.to_string())
    else:
        print("Unknown format:")
        print(upcoming)

    upcoming_raw = client.dividend.upcoming(raw=True)
    print(f"\nRaw: {upcoming_raw}")
except Exception as e:
    print(f"ERROR: {type(e).__name__}: {e}")

print("\n" + "=" * 72)
print("DONE")
print("=" * 72)
