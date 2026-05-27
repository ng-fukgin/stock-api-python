# stock-api-python

[![Python](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Requests](https://img.shields.io/badge/dependencies-requests-orange.svg)](https://pypi.org/project/requests/)\n
Real-time quotes and K-line (candlestick) data for A-shares, HK stocks, and US stocks.
Pure Python, zero extra dependencies beyond `requests`.

> 💡 Inspired by [@zhangxiangliang](https://github.com/zhangxiangliang)'s [stock-api](https://github.com/zhangxiangliang/stock-api) (JavaScript/TypeScript).  
> The original is elegantly designed but not accessible to Python users.  
> This project reimplements the same idea in Python for data analysis and quant research. Thanks to the original author 🙏

[中文文档](README.md)

---

## Data Source Status

> ⚠️ Platform APIs change frequently. The table below reflects current real-world test results.

| Source | K-line Status | Notes |
|--------|:------------:|-------|
| **Tencent** | ✅ Working | Daily/weekly/monthly, no rate limit — **recommended** |
| **EastMoney** | ⚠️ Rate-limited | Daily/weekly/monthly: connection dropped on consecutive requests; random delay applied automatically. **Minute K-line is stable.** |
| Sina | ❌ Offline | Returns `Service not valid` |
| NetEase | ❌ Offline | DNS resolution failure on `img1.money.126.net` |

`AutoKline` fallback order: **Tencent → EastMoney** (offline sources are excluded).

---

## Features

| Feature | EastMoney | Tencent | Sina | NetEase |
|---------|:---------:|:-------:|:----:|:-------:|
| Single stock real-time quote | ✅ | ✅ | ✅ | — |
| Multiple stocks real-time quote | ✅ | ✅ | ✅ | — |
| Search stocks | ✅ | ✅ | ✅ | — |
| Daily / Weekly / Monthly K-line | ✅ | ✅ | ❌ | ❌ |
| Minute K-line (1/5/15/30/60m) | ✅ | — | — | — |
| Auto fallback (multi-source) | ✅ | — | — | — |

---

## Installation

```bash
git clone https://github.com/ng-fukgin/stock-api-python.git
cd stock-api-python
pip install -e .
```

> Only depends on `requests`. No other third-party libraries required.

---

## Stock Code Format

Use `EXCHANGE_PREFIX + CODE`:

| Exchange | Prefix | Example |
|----------|--------|---------|
| Shanghai Stock Exchange | `SH` | `SH600000`, `SH510500` |
| Shenzhen Stock Exchange | `SZ` | `SZ000001`, `SZ300750` |
| Hong Kong Stock Exchange | `HK` | `HK00700` |
| US Stock Exchange | `US` | `USAAPL`, `USBABA` |

---

## Real-time Quotes

### Get a single stock

```python
from stock_api.index import Tencent, Sina, Eastmoney, Auto

stock = Tencent.get_stock("SH600000")
stock = Sina.get_stock("SH600000")
stock = Eastmoney.get_stock("SH600000")

print(stock.to_dict())
```

Output:

```json
{
  "code": "SH600000",
  "name": "浦发银行",
  "percent": 0.0123,
  "now": 7.85,
  "low": 7.80,
  "high": 7.92,
  "yesterday": 7.76,
  "source": "tencent"
}
```

### Get multiple stocks

```python
from stock_api.index import Tencent

stocks = Tencent.get_stocks(["SH600000", "SZ000651", "SH510500"])
for s in stocks:
    print(f"{s.name}: {s.now} ({s.percent:+.2%})")
```

### Search stocks

```python
from stock_api.index import Eastmoney

results = Eastmoney.search_stocks("贵州茅台")
for s in results:
    print(s.code, s.name)
```

### Auto fallback (recommended)

`Auto` tries Tencent → Sina → EastMoney in order, returning the first successful result:

```python
from stock_api.index import Auto

stock = Auto.get_stock("SH600000")
print(stock.source)  # shows which source was actually used
```

#### inspect_stock — check all sources at once

```python
from stock_api.index import Auto

result = Auto.inspect_stock("SH600000")
# {
#   "code": "SH600000",
#   "source": "tencent",
#   "stock": { ... },
#   "sources": [
#     {"source": "tencent",   "status": "success", "stock": { ... }},
#     {"source": "sina",      "status": "success", "stock": { ... }},
#     {"source": "eastmoney", "status": "error",   "error": "..."}
#   ]
# }
```

---

## K-line (Candlestick) Data

### Daily K-line

```python
from stock_api.stocks.kline import get_daily_kline

# Auto source selection (Tencent → EastMoney)
klines = get_daily_kline("SH600000")

# Specify a source
klines = get_daily_kline("SH600000", source="tencent")    # recommended
klines = get_daily_kline("SH600000", source="eastmoney")  # rate-limited, see notes

# Specify number of bars (default: 100)
klines = get_daily_kline("SH600000", limit=200)

for k in klines:
    print(k.to_dict())
```

Output:

```json
{
  "date": "2024-05-20",
  "open": 7.85,
  "close": 7.91,
  "high": 7.95,
  "low": 7.80,
  "volume": 123456.0,
  "source": "tencent"
}
```

### Weekly / Monthly K-line

```python
from stock_api.stocks.kline import get_weekly_kline, get_monthly_kline

weekly  = get_weekly_kline("SH600000")
monthly = get_monthly_kline("SH600000", source="tencent")
```

### Minute K-line

Minute K-line is currently only supported by EastMoney and has **no rate limit**:

```python
from stock_api.stocks.kline import get_minute_kline

# Supported intervals: 1m, 5m, 15m, 30m, 60m (default: 5m)
klines = get_minute_kline("SH600000", "5m")
klines = get_minute_kline("SH600000", "15m", limit=200)
klines = get_minute_kline("SH600000", "60m")
```

> **About `limit` and start date**: The EastMoney minute K-line API returns the **N most recent bars
> counting back from now**. There is no fixed start date — the range is entirely controlled by `limit`.
> For example, `limit=200` returns the 200 most recent bars.

### Use source classes directly

```python
from stock_api.stocks.kline import EastmoneyKline, TencentKline

# Tencent — daily/weekly/monthly, no rate limit
klines = TencentKline.get_daily_kline("SH600000", limit=50)
klines = TencentKline.get_weekly_kline("SH600519")
klines = TencentKline.get_monthly_kline("SZ000001")

# EastMoney — daily/weekly/monthly are rate-limited; minute K-line is stable
klines = EastmoneyKline.get_daily_kline("SH600000", limit=50)
klines = EastmoneyKline.get_minute_kline("SH600000", "30m", limit=100)
```



---

## EastMoney Rate Limit

The EastMoney daily/weekly/monthly K-line API drops connections when requests are made too quickly.
The library handles this automatically:

- Adds a **1–3 second random delay** before each daily/weekly/monthly request
- Reuses a global `Session` to keep TCP connections alive
- Automatically rebuilds the session after a failure

For bulk historical data across many stocks, **use Tencent** — no delays needed:

```python
codes = ["SH600000", "SH600519", "SZ000001", "SZ300750"]

# Recommended: Tencent, no delay
klines_map = {code: TencentKline.get_daily_kline(code, limit=250) for code in codes}

# Fallback: EastMoney, auto-delays 1–3 s per request
from stock_api.stocks.kline import EastmoneyKline
klines_map = {code: EastmoneyKline.get_daily_kline(code, limit=250) for code in codes}
```

---

## CLI

```bash
# Get a single stock
stock-api get-stock SH510500

# Get multiple stocks
stock-api get-stocks SH510500 SZ000651 SH600519

# Search stocks
stock-api search 格力电器

# Specify data source
stock-api get-stock SH600000 --source tencent
stock-api search 茅台 --source tencent

# Inspect all sources for a stock
stock-api inspect-stock SH600000
```

All output is formatted JSON.

---

## Data Structures

### Stock

| Field | Type | Description |
|-------|------|-------------|
| `code` | str | Stock code (e.g. `SH600000`) |
| `name` | str | Stock name |
| `percent` | float | Change ratio (decimal, `0.0123` = +1.23%) |
| `now` | float | Current price |
| `low` | float | Today's low |
| `high` | float | Today's high |
| `yesterday` | float | Previous close |
| `open` | float | Today's open |
| `volume` | float | Volume (in lots) |
| `amount` | float | Amount (in CNY) |
| `amplitude` | float | Amplitude |
| `turnover` | float | Turnover rate |
| `pe` | float | PE (Dynamic / TTM) |
| `pb` | float | PB |
| `total_market_cap` | float | Total market capitalization |
| `circulating_market_cap` | float | Circulating market capitalization |
| `raw` | any | Raw data from API |
| `source` | str | Data source used |

### Kline

| Field | Type | Description |
|-------|------|-------------|
| `date` | str | Date (daily: `2024-05-20`, minute: `2024-05-20 09:30`) |
| `open` | float | Open price |
| `close` | float | Close price |
| `high` | float | High price |
| `low` | float | Low price |
| `volume` | float | Volume (in lots) |
| `source` | str | Data source used |

---

## Notes

- This project uses publicly accessible quote APIs. Data is for personal learning and research only — please do not use it for commercial purposes.
- Platform APIs change frequently. If requests start failing, switch to Tencent or check the project page for updates.
- Minute K-line history is limited by platform policy, typically a few hundred bars at most.

---

## Credits

Interface design and data source selection are deeply inspired by [@zhangxiangliang](https://github.com/zhangxiangliang)'s [stock-api](https://github.com/zhangxiangliang/stock-api). Thank you for the great open-source work 🎉

---

## License

MIT
