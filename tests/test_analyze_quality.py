"""
Comprehensive test of the analyze engine quality.

Tests:
  1) client.analyze("PTT") full display
  2) client.analyze("PTT").overall_score sanity
  3) client.analyze.quick("PTT") Thai output
  4) Cross-stock comparison: PTT, SCC, KBANK, AOT, CPALL, TRUE, BBL, SCB
  5) Recommendation diversity check (all HOLD?)
  6) Support/resistance realism
  7) Stop loss reasonableness
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from py_thaistock import ThaistockClient

STOCKS = ["PTT", "SCC", "KBANK", "AOT", "CPALL", "TRUE", "BBL", "SCB"]

client = ThaistockClient(timeout=45)

print("=" * 70)
print("  ANALYZE ENGINE QUALITY REPORT")
print("=" * 70)
print()

# ==== 1) Full display for PTT ====
print("==== 1) client.analyze('PTT') full display ====")
print()
ptt = client.analyze("PTT")
print(ptt.display)
print()

# ==== 2) overall_score ====
print("==== 2) client.analyze('PTT').overall_score ====")
print("  overall_score  =", ptt.overall_score)
print("  recommendation =", ptt.recommendation)
print("  technical      =", ptt.technical_score)
print("  fundamental    =", ptt.fundamental_score)
print("  target_price   =", ptt.target_price)
print("  stop_loss      =", ptt.stop_loss)
print("  upside_pct     =", ptt.upside_pct)
print("  downside_pct   =", ptt.downside_pct)
print()

# ==== 3) Quick Thai output ====
print("==== 3) client.analyze.quick('PTT') ====")
quick = client.analyze.quick("PTT")
print(" ", quick)
print()

# ==== 4) Cross-stock comparison ====
print("==== 4) Cross-stock comparison ====")
print()
results = {}
for sym in STOCKS:
    try:
        r = client.analyze(sym)
        results[sym] = r
        print("  %-6s | price=%10.2f | tech=%3d | fund=%3d | overall=%3d | %-12s | target=%10.2f | stop=%10.2f | up=%+6.1f%% | dn=%+6.1f%%" % (
            sym, r.price or 0, r.technical_score, r.fundamental_score,
            r.overall_score, r.recommendation,
            r.target_price or 0, r.stop_loss or 0,
            r.upside_pct or 0, r.downside_pct or 0))
        if r.reasons_to_buy:
            print("         BUY reasons:", r.reasons_to_buy[:2])
        if r.reasons_to_sell:
            print("         SELL reasons:", r.reasons_to_sell[:2])
    except Exception as e:
        print("  %-6s | ERROR: %s" % (sym, e))
    print()
print()

# ==== 5) Recommendation diversity ====
print("==== 5) Recommendation diversity ====")
rec_counts = {}
for sym, r in results.items():
    rec = r.recommendation
    rec_counts[rec] = rec_counts.get(rec, 0) + 1
print("  Distribution:", rec_counts)
all_hold = all(r.recommendation == "HOLD" for r in results.values())
print("  All HOLD?", all_hold)
all_same = len(set(r.recommendation for r in results.values())) <= 1
print("  All same recommendation?", all_same)
print()

# ==== 6) Support/resistance realism ====
print("==== 6) Support/Resistance realism ====")
for sym, r in results.items():
    tech = client.analyze.technical(sym)
    print("  %-6s | price=%.2f" % (sym, r.price or 0))
    print("         Support   :", ["%.2f" % s for s in tech.support_levels[:3]])
    print("         Resistance:", ["%.2f" % res for res in tech.resistance_levels[:3]])
    # Check: is any support level ABOVE current price? (wrong)
    for s in tech.support_levels:
        if s > (r.price or 0):
            print("         *** BUG: Support %.2f > current price %.2f!" % (s, r.price or 0))
    # Check: is any resistance level BELOW current price? (wrong)
    for res in tech.resistance_levels:
        if res < (r.price or 0):
            print("         *** BUG: Resistance %.2f < current price %.2f!" % (res, r.price or 0))
    print()

# ==== 7) Stop loss reasonableness ====
print("==== 7) Stop loss reasonableness ====")
for sym, r in results.items():
    if r.price and r.price > 0 and r.stop_loss:
        pct_from_entry = (r.price - r.stop_loss) / r.price * 100
        flag = ""
        if pct_from_entry > 15:
            flag = " *** TOO FAR (>15% below price) -- not a useful stop loss"
        elif pct_from_entry < 1:
            flag = " *** TOO TIGHT (<1% below price) -- would get stopped out by noise"
        if pct_from_entry < 0:
            flag = " *** BROKEN: stop loss ABOVE current price!"
        print("  %-6s | stop=%.2f | price=%.2f | %.1f%% below price%s" % (
            sym, r.stop_loss, r.price, pct_from_entry, flag))
    else:
        print("  %-6s | stop loss = N/A or price unknown" % sym)
print()

# ==== 8) Detailed fundamental scoring breakdown ====
print("==== 8) Fundamental scoring detail ====")
for sym, r in results.items():
    fund = client.analyze.fundamental(sym)
    print("  %-6s | PE=%s | PBV=%s | Div=%s | Beta=%s | val=%d | div=%d | risk=%d | final_score=%d" % (
        sym, fund.pe, fund.pbv, fund.dividend_yield, fund.beta,
        fund.valuation_score, fund.dividend_score, fund.risk_score, fund.score))
    print("         Summary:", fund.summary)
    print("         Details:", fund.details)
    print()

# ==== 9) Source data check ====
print("==== 9) Source data availability ====")
for sym in STOCKS:
    try:
        from py_thaistock.price.quote import get_quote
        from py_thaistock.price.historical import get_history
        from py_thaistock.fundamental.profile import get_profile
        q = get_quote(client._session, sym)
        h = get_history(client._session, sym, interval="1d")
        p = get_profile(client._session, sym)
        price = q.iloc[0].get("last") if q is not None and len(q) > 0 else "N/A"
        bars = len(h) if h is not None else 0
        pe = p.iloc[0].get("trailing_pe") if p is not None and len(p) > 0 else "N/A"
        sector = p.iloc[0].get("sector") if p is not None and len(p) > 0 else "N/A"
        print("  %-6s | price=%s | bars=%s | PE=%s | sector='%s'" % (sym, price, bars, pe, sector))
    except Exception as e:
        print("  %-6s | ERROR: %s" % (sym, e))

# Check if sector is available
print()
print("==== Checking sector data raw ====")
for sym in STOCKS[:3]:
    from py_thaistock.fundamental.profile import get_profile
    p = get_profile(client._session, sym, raw=True)
    if isinstance(p, dict):
        for k in sorted(p.keys()):
            if "sector" in str(k).lower() or "industry" in str(k).lower():
                print("  %s: %s = %s" % (sym, k, p.get(k)))
    else:
        print("  %s: not a dict (type=%s)" % (sym, type(p)))

print()
print("=" * 70)
print("  REPORT COMPLETE")
print("=" * 70)
