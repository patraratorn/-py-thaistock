# Changelog

All notable changes to py-thaistock will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [0.1.0] — 2024-07-23

### Added

#### Core
- `ThaistockClient` — main entry point with lazy-loaded sub-modules
- `Session` — shared HTTP client and cache manager
- Custom exception hierarchy (`ThaistockError`, `ConnectionError`, etc.)
- Persistent SQLite-based caching via `diskcache` with per-data-type TTLs
- Automatic retry with exponential backoff via `tenacity`
- Symbol normalization utilities (case-insensitive)

#### Price Module
- `client.price.quote()` — real-time (delayed) quotes from Settrade
- `client.price.quotes()` — batch quotes for multiple symbols
- `client.price.history()` — historical OHLCV with daily/weekly/monthly aggregation

#### Market Module
- `client.market.listings()` — all SET/mai listed securities
- `client.market.index()` / `.indices()` — SET, SET50, SET100, mai, sSET
- `client.market.sectors()` — industry sector performance
- `client.market.foreign_flow()` — daily foreign investor flow

#### Fundamental Module
- `client.fundamental.profile()` — company profile and key statistics
- `client.fundamental.income_statement()` — income statement (quarterly/annual)
- `client.fundamental.balance_sheet()` — balance sheet (quarterly/annual)
- `client.fundamental.cash_flow()` — cash flow statement (quarterly/annual)
- `client.fundamental.ratios()` — key financial ratios

#### Dividend Module
- `client.dividend.history()` — dividend payment history
- `client.dividend.upcoming()` — upcoming XD dates
- `client.dividend.calendar()` — annual dividend calendar

#### Corporate Module
- `client.corporate.major_shareholders()` — top major shareholders
- `client.corporate.insider_trades()` — insider trading reports

### Infrastructure
- MIT License
- CI/CD with GitHub Actions (lint + type-check + test on 3 OS × 3 Python versions)
- Code quality: Ruff, MyPy, pytest
- Bilingual README (English + Thai)

---

[0.1.0]: https://github.com/pythaistock/py-thaistock/releases/tag/v0.1.0
