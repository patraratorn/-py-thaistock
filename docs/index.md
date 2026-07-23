# py-thaistock Documentation

The trusted data foundation for Thailand's $500B capital market.

## Quick Start

```python
from py_thaistock import ThaistockClient

client = ThaistockClient()

# Get a stock quote
client.price.quote("PTT")

# Analyze a stock
result = client.analyze("PTT")
print(result.display)

# Compare stocks
print(client.compare("PTT", "SCC", "KBANK"))
```

## API Reference

### Price
- `client.price.quote(symbol)` — Real-time quote
- `client.price.quotes(symbols)` — Batch quotes
- `client.price.history(symbol, start, end, interval)` — OHLCV

### Market
- `client.market.index(name)` — SET Index
- `client.market.indices()` — All indices
- `client.market.listings()` — All securities
- `client.market.sectors()` — Sector performance

### Fundamental
- `client.fundamental.profile(symbol)` — Company profile
- `client.fundamental.ratios(symbol)` — Financial ratios
- `client.fundamental.income_statement(symbol)` — Income statement

### Analyze
- `client.analyze(symbol)` — Full BUY/SELL/HOLD analysis
- `client.analyze.quick(symbol)` — Thai one-liner
- `client.analyze.technical(symbol)` — Technical only
- `client.analyze.fundamental(symbol)` — Fundamental only

### Dividend
- `client.dividend.history(symbol)` — Dividend history
- `client.dividend.calendar(year)` — Annual calendar

### Screener
- `client.screener.top_gainers(n)` — Top gainers
- `client.screener.top_losers(n)` — Top losers
- `client.screener.top_volume(n)` — Most active
- `client.screener.high_dividend(min_yield)` — High dividend

### Calendar
- `client.calendar.is_market_open()` — Trading status
- `client.calendar.get_holidays(year)` — SET holidays
- `client.calendar.smart_cache_ttl()` — Optimal cache TTL

### Validate
- `client.validate.verify_price(symbol)` — Cross-source trust check

### Compare
- `client.compare(*symbols)` — Side-by-side comparison

## Interfaces

### Python Library
```python
from py_thaistock import ThaistockClient
client = ThaistockClient()
```

### CLI
```bash
thaistock analyze PTT
thaistock compare PTT SCC KBANK
thaistock top gainers
```

### MCP Server (AI Agents)
```json
{
  "mcpServers": {
    "thaistock": {
      "command": "python",
      "args": ["path/to/mcp_server.py"]
    }
  }
}
```

### LINE Bot
```bash
pip install line-bot-sdk flask
python examples/line_bot.py
```

### Thai Language
```python
from py_thaistock.thai import ThaiClient
c = ThaiClient()
c.ราคา.สรุป("PTT")
c.ตลาด.สรุปตลาด()
```
