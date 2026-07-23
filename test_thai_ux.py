# -*- coding: utf-8 -*-
"""Test Thai API from a Thai-only investor perspective."""
import sys
import io
import traceback

# Force UTF-8 output
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from py_thaistock.thai import ThaiClient

c = ThaiClient()

print('=' * 60)
print('TEST 1: c.ราคา.สรุป("PTT")')
print('=' * 60)
try:
    result = c.ราคา.สรุป('PTT')
    print(result)
except Exception as e:
    print(f'ERROR: {e}')
    traceback.print_exc()

print()
print('=' * 60)
print('TEST 2: c.ตลาด.สรุปตลาด()')
print('=' * 60)
try:
    result = c.ตลาด.สรุปตลาด()
    print(result)
except Exception as e:
    print(f'ERROR: {e}')
    traceback.print_exc()

print()
print('=' * 60)
print('TEST 3: c.คัดกรอง.หุ้นขึ้นมากสุด(5)')
print('=' * 60)
try:
    result = c.คัดกรอง.หุ้นขึ้นมากสุด(5)
    print(f'Type: {type(result).__name__}')
    print(result.to_string())
    print()
    print('COLUMNS:', list(result.columns))
except Exception as e:
    print(f'ERROR: {e}')
    traceback.print_exc()

print()
print('=' * 60)
print('TEST 4: c.คัดกรอง.หุ้นลงมากสุด(5)')
print('=' * 60)
try:
    result = c.คัดกรอง.หุ้นลงมากสุด(5)
    print(f'Type: {type(result).__name__}')
    print(result.to_string())
    print()
    print('COLUMNS:', list(result.columns))
except Exception as e:
    print(f'ERROR: {e}')
    traceback.print_exc()

print()
print('=' * 60)
print('TEST 5: c.ปันผล.ประวัติ("PTT")')
print('=' * 60)
try:
    result = c.ปันผล.ประวัติ('PTT')
    print(f'Type: {type(result).__name__}')
    print(result.to_string())
    print()
    if hasattr(result, 'columns'):
        print('COLUMNS:', list(result.columns))
    if hasattr(result, 'dtypes'):
        print('DTYPES:')
        print(result.dtypes)
except Exception as e:
    print(f'ERROR: {e}')
    traceback.print_exc()

print()
print('=' * 60)
print('TEST 6: Explore what other English leaks exist')
print('=' * 60)

# Check what other English terms appear in the API
print()
print('-- c.ราคา methods --')
print([m for m in dir(c.ราคา) if not m.startswith('_')])

print()
print('-- c.ตลาด methods --')
print([m for m in dir(c.ตลาด) if not m.startswith('_')])

print()
print('-- c.คัดกรอง methods --')
print([m for m in dir(c.คัดกรอง) if not m.startswith('_')])

print()
print('-- c.ปันผล methods --')
print([m for m in dir(c.ปันผล) if not m.startswith('_')])

c.close()
