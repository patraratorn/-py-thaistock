# Changelog

## [1.0.0] — 2026-07-23

### Production Release

After 10 iterations of development and real-world testing, py-thaistock v1.0.0 is ready.

**Core Engine:**
- Price data via Yahoo Finance (real-time, historical OHLCV)
- Market data via TradingView (2,253+ securities)
- SET indices (SET, SET50, SET100, mai, sSET)

**Analysis Engine:**
- Technical: RSI, MACD, Moving Averages, Bollinger Bands, Support/Resistance
- Fundamental: PE, PBV, Dividend Yield scoring vs sector benchmarks
- Consensus: BUY / SELL / HOLD with price targets and stop loss

**Trust Layer:**
- Cross-source validation (Yahoo Finance + TradingView)
- Trust scoring: high / medium / low / conflict
- Source provenance for every data point

**User Interfaces:**
- Python API: `client.analyze("PTT")`
- CLI: `thaistock analyze PTT`
- MCP Server: 10 tools for AI agents (Claude, Cursor, Copilot)
- LINE Bot: Natural language Thai queries
- Thai Language API: `c.ราคา.สรุป("PTT")`

**Infrastructure:**
- Smart caching with market-hours awareness
- SET trading calendar with Thai holidays
- Automatic retry with exponential backoff
- Symbol registry with mai stock awareness
- Graceful error messages with actionable suggestions

**Quality:**
- 41 tests, all passing
- CI/CD on 3 OS × 3 Python versions
- Bilingual documentation (English + Thai)
- MIT License

---

## [0.5.0] — MCP Server
## [0.4.0] — CLI Tool
## [0.3.0] — Cross-source Validation
## [0.2.0] — Better Errors & mai Awareness
## [0.1.0] — Initial Release

[1.0.0]: https://github.com/pythaistock/py-thaistock/releases/tag/v1.0.0
