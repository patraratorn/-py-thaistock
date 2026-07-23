# 🐍 py-thaistock · หุ้นไทยใน Python

<div align="center">

[![PyPI Version](https://img.shields.io/pypi/v/py-thaistock.svg)](https://pypi.org/project/py-thaistock/)
[![Python](https://img.shields.io/pypi/pyversions/py-thaistock.svg)](https://pypi.org/project/py-thaistock/)
[![License](https://img.shields.io/github/license/pythaistock/py-thaistock.svg)](https://github.com/pythaistock/py-thaistock/blob/main/LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/pythaistock/py-thaistock/ci.yml?branch=main)](https://github.com/pythaistock/py-thaistock/actions)
[![Stars](https://img.shields.io/github/stars/pythaistock/py-thaistock?style=social)](https://github.com/pythaistock/py-thaistock)

**The missing Python library for the Thai stock market.**

*ดึงข้อมูลหุ้นไทย งบการเงิน เงินปันผล และอื่นๆ ออกมาเป็น pandas DataFrame พร้อมใช้ทันที*

[English](#english) | [ภาษาไทย](#ภาษาไทย)

</div>

---

## English

### The Problem

Thailand's stock market (SET) is the **23rd largest in the world** with over **800 listed companies** and **$500B market cap** — yet there is **no decent Python library** to programmatically access its data. Developers and analysts must:

- Manually scrape data from multiple websites (Settrade, SET, SEC)
- Parse inconsistent HTML with different Thai/English field names
- Handle rate limits, caching, and error recovery themselves
- Waste days writing boilerplate before getting to actual analysis

### The Solution

**py-thaistock** is a batteries-included Python library that fetches Thai stock market data and returns it as clean pandas DataFrames.

```python
from py_thaistock import ThaistockClient

client = ThaistockClient()

# Get real-time quotes (delayed 15 min)
client.price.quote("PTT")

# Get historical OHLCV data
client.price.history("PTT", start="2024-01-01", end="2024-06-30")

# Get financial statements (งบการเงิน)
client.fundamental.income_statement("PTT", period="annual")

# Get all SET-listed companies
client.market.listings()

# Get SET Index data
client.market.index("SET")

# Get dividend history
client.dividend.history("PTT")
```

### Features

| Module | What You Get |
|--------|-------------|
| `client.price` | Real-time (delayed) quotes, historical OHLCV (daily/weekly/monthly) |
| `client.market` | SET indices, all listed securities, sector performance, foreign flow |
| `client.fundamental` | Company profiles, income statement, balance sheet, cash flow, financial ratios |
| `client.dividend` | Dividend history, upcoming XD dates, annual calendar |
| `client.corporate` | Major shareholders, insider trading reports (แบบ 59-2) |

### Installation

```bash
pip install py-thaistock
```

Requires Python 3.10+.

### Why py-thaistock?

- **Pandas-native** — every method returns a DataFrame, ready for analysis, plotting, or machine learning
- **Persistent caching** — SQLite-backed disk cache with sensible TTLs; never hit rate limits
- **Automatic retry** — exponential backoff on network errors; robust to SET website hiccups
- **Thai + English** — field names in English, tolerant of Thai-language data sources
- **Lightweight** — minimal dependencies (httpx, pandas, beautifulsoup4, pydantic, diskcache)
- **MIT licensed** — use it in commercial products, academic research, or personal projects

### Tech Stack

`httpx` × `pandas` × `BeautifulSoup4` × `pydantic` × `diskcache` × `tenacity`

### Data Sources

Data is scraped from public websites with respect for rate limits:

- **[Settrade](https://www.settrade.com/)** — quotes and financial ratios
- **[SET](https://www.set.or.th/)** — listings, indices, financial statements, dividends
- **[SEC Thailand](https://market.sec.or.th/)** — insider trading reports

### Contributing

We welcome contributions! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

Ideas for your first PR:
- Add support for a new data source
- Add tests for an uncovered module
- Improve Thai language parsing
- Add a new example (screener, portfolio tracker)

### License

MIT — see [LICENSE](LICENSE).

---

## ภาษาไทย

### ปัญหา

ตลาดหลักทรัพย์แห่งประเทศไทยเป็นตลาดหุ้น**อันดับ 23 ของโลก** มีบริษัทจดทะเบียนกว่า **800 บริษัท** และมูลค่าตลาดกว่า **500 พันล้านดอลลาร์สหรัฐ** — แต่กลับ**ไม่มี Python library ดีๆ** สำหรับดึงข้อมูลตลาดหุ้นไทยอย่างเป็นระบบ นักพัฒนาและนักวิเคราะห์ต้อง:

- เขียนโค้ด scrape ข้อมูลจากหลายเว็บไซต์เอง
- จัดการกับ HTML ที่มีชื่อฟิลด์ทั้งภาษาไทยและอังกฤษ
- รับมือกับ rate limit, cache, error handling เอง
- เสียเวลาเป็นวันๆ กับ boilerplate ก่อนจะเริ่มวิเคราะห์จริง

### ทางออก

**py-thaistock** คือไลบรารี Python ที่รวบรวมทุกอย่างไว้ในที่เดียว — ดึงข้อมูล ออกมาเป็น pandas DataFrame สวยๆ พร้อมใช้

```python
from py_thaistock import ThaistockClient

client = ThaistockClient()

# ราคาปัจจุบัน (หน่วง 15 นาที)
client.price.quote("PTT")

# ราคาย้อนหลัง OHLCV
client.price.history("PTT", start="2024-01-01", end="2024-06-30")

# งบการเงิน
client.fundamental.income_statement("PTT", period="annual")

# รายชื่อหลักทรัพย์ทั้งหมด
client.market.listings()

# ดัชนี SET
client.market.index("SET")

# ประวัติเงินปันผล
client.dividend.history("PTT")
```

### ฟีเจอร์

| โมดูล | ข้อมูลที่ได้ |
|--------|-------------|
| `client.price` | ราคาล่าสุด, OHLCV ย้อนหลัง (รายวัน/สัปดาห์/เดือน) |
| `client.market` | ดัชนี SET, รายชื่อหุ้นทั้งหมด, ผลตอบแทนราย sector, กระแสเงินต่างชาติ |
| `client.fundamental` | ข้อมูลบริษัท, งบกำไรขาดทุน, งบดุล, งบกระแสเงินสด, อัตราส่วนทางการเงิน |
| `client.dividend` | ประวัติปันผล, วัน XD ที่กำลังจะมาถึง, ปฏิทินปันผล |
| `client.corporate` | ผู้ถือหุ้นรายใหญ่, รายงานการซื้อขายของผู้บริหาร (แบบ 59-2) |

### ติดตั้ง

```bash
pip install py-thaistock
```

ต้องการ Python 3.10 ขึ้นไป

### ทำไมต้อง py-thaistock?

- **Pandas ทุกคำสั่ง** — ทุกเมธอดคืนค่าเป็น DataFrame พร้อมเอาไปวิเคราะห์ พล็อตกราฟ หรือทำ machine learning ต่อทันที
- **แคชอัตโนมัติ** — ใช้ SQLite เก็บแคชพร้อม TTL อัจฉริยะ ไม่โดน rate limit
- **Retry อัตโนมัติ** — exponential backoff เมื่อเน็ตเวิร์กล่ม
- **รองรับสองภาษา** — ชื่อฟิลด์เป็นอังกฤษ ยืดหยุ่นกับแหล่งข้อมูลภาษาไทย
- **เบาและน้อย** — dependencies แค่ 6 ตัว
- **MIT License** — ใช้ในงานวิจัย โปรเจกต์ส่วนตัว หรือของบริษัทได้เต็มที่

### การ Contribute

คนไทยช่วยกันพัฒนา! อ่าน [CONTRIBUTING.md](CONTRIBUTING.md) — ไอเดียสำหรับ PR แรก:

- เพิ่มแหล่งข้อมูลใหม่
- เพิ่ม test ให้โมดูลที่ยังไม่ครอบคลุม
- ปรับปรุงการ parse ข้อมูลภาษาไทย
- เขียนตัวอย่างใหม่ๆ (stock screener, portfolio tracker)

### Roadmap

| Version | Features |
|---------|----------|
| **v0.1.0** ✅ | Core: quotes, historical, listings, indices, financials, dividends |
| **v0.2.0** 🔜 | Async client, WebSocket streaming real-time data |
| **v0.3.0** | SEC filings, insider trading alerts, SET news feed |
| **v0.4.0** | Screeners (value, growth, dividend), backtest utilities |
| **v0.5.0** | Multi-broker API support (InnovestX, Dime, KTB) |
| **v1.0.0** | Stable API, full documentation, community plugins |

---

<div align="center">

**⭐ Star this repo if you find it useful!**

Made with ❤️ in Thailand 🇹🇭

</div>
