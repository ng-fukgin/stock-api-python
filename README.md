# stock-api-python

[![Python](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Requests](https://img.shields.io/badge/dependencies-requests-orange.svg)](https://pypi.org/project/requests/)

A股 / 港股 / 美股实时行情与K线数据接口，纯 Python 实现，零额外依赖。

> 💡 本项目灵感来自 [@zhangxiangliang](https://github.com/zhangxiangliang) 的 [stock-api](https://github.com/zhangxiangliang/stock-api)（JavaScript/TypeScript 版）。  
> 原版设计优雅，但对 Python 用户不够友好，遂参照其接口设计思路用 Python 重新实现，  
> 方便数据分析、量化研究等场景直接上手使用。感谢原作者的开源贡献 🙏

[English Documentation](README_EN.md)

---

## 数据源现状

> ⚠️ 各平台接口持续变化，以下状态为当前实测结果，请以实际使用为准。

| 数据源 | K线状态 | 说明 |
|--------|:-------:|------|
| **腾讯** | ✅ 可用 | 日/周/月K线，无频率限制，**推荐首选** |
| **东方财富** | ⚠️ 限速 | 日/周/月K线连续请求会被断连，加随机延迟后可用；**分钟K线稳定可用** |
| 新浪 | ❌ 已下线 | 接口返回 `Service not valid`，不可用 |
| 网易 | ❌ 已下线 | 域名 `img1.money.126.net` DNS 解析失败，不可用 |

AutoKline 当前兜底顺序：**腾讯 → 东方财富**（已下线的数据源不参与兜底）。

---

## 功能概览

| 功能 | 东方财富 | 腾讯 | 新浪 | 网易 |
|------|:------:|:----:|:----:|:----:|
| 获取单只股票实时数据 | ✅ | ✅ | ✅ | — |
| 获取多只股票实时数据 | ✅ | ✅ | ✅ | — |
| 搜索股票代码 | ✅ | ✅ | ✅ | — |
| 日 / 周 / 月 K 线 | ✅ | ✅ | ❌ | ❌ |
| 分钟 K 线（1/5/15/30/60m）| ✅ | — | — | — |
| 多源自动兜底 | ✅ | — | — | — |

---

## 安装

```bash
git clone https://github.com/ng-fukgin/stock-api-python.git
cd stock-api-python
pip install -e .
```

> 仅依赖 `requests`，无其他三方库。

---

## 股票代码规范

统一使用 `交易所前缀 + 股票代码` 格式：

| 交易所 | 前缀 | 示例 |
|--------|------|------|
| 上海交易所 | `SH` | `SH600000`、`SH510500` |
| 深圳交易所 | `SZ` | `SZ000001`、`SZ300750` |
| 香港交易所 | `HK` | `HK00700` |
| 美国交易所 | `US` | `USAAPL`、`USBABA` |

---

## 实时行情

### 获取单只股票

```python
from stock_api.index import Tencent, Sina, Eastmoney, Auto

stock = Tencent.get_stock("SH600000")
stock = Sina.get_stock("SH600000")
stock = Eastmoney.get_stock("SH600000")

print(stock.to_dict())
```

输出：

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

### 获取多只股票

```python
from stock_api.index import Tencent

stocks = Tencent.get_stocks(["SH600000", "SZ000651", "SH510500"])
for s in stocks:
    print(f"{s.name}: {s.now} ({s.percent:+.2%})")
```

### 搜索股票

```python
from stock_api.index import Eastmoney

results = Eastmoney.search_stocks("贵州茅台")
for s in results:
    print(s.code, s.name)
```

### 自动兜底（推荐）

`Auto` 会依次尝试腾讯 → 新浪 → 东方财富，返回第一个成功的结果：

```python
from stock_api.index import Auto

stock = Auto.get_stock("SH600000")
print(stock.source)  # 显示实际使用的数据源
```

#### inspect_stock — 查看所有数据源状态

```python
from stock_api.index import Auto

result = Auto.inspect_stock("SH600000")
# {
#   "code": "SH600000",
#   "source": "tencent",         # 实际使用的源
#   "stock": { ... },            # 股票数据
#   "sources": [                 # 各数据源详情
#     {"source": "tencent",   "status": "success", "stock": { ... }},
#     {"source": "sina",      "status": "success", "stock": { ... }},
#     {"source": "eastmoney", "status": "error",   "error": "..."}
#   ]
# }
```

---

## K 线数据

### 日 K 线

```python
from stock_api.stocks.kline import get_daily_kline

# 自动选择数据源（腾讯 → 东方财富）
klines = get_daily_kline("SH600000")

# 指定数据源
klines = get_daily_kline("SH600000", source="tencent")    # 推荐
klines = get_daily_kline("SH600000", source="eastmoney")  # 有频率限制，见注意事项

# 指定返回条数（默认 100）
klines = get_daily_kline("SH600000", limit=200)

for k in klines:
    print(k.to_dict())
```

输出：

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

### 周 / 月 K 线

```python
from stock_api.stocks.kline import get_weekly_kline, get_monthly_kline

weekly  = get_weekly_kline("SH600000")
monthly = get_monthly_kline("SH600000", source="tencent")
```

### 分钟 K 线

分钟 K 线目前仅东方财富支持，**无频率限制**，可连续请求：

```python
from stock_api.stocks.kline import get_minute_kline

# 支持周期：1m、5m、15m、30m、60m（默认 5m）
klines = get_minute_kline("SH600000", "5m")
klines = get_minute_kline("SH600000", "15m", limit=200)
klines = get_minute_kline("SH600000", "60m")
```

> **关于 `limit` 和起始日期**：东方财富分钟K线接口返回的是**截止当前时刻往前数 N 根 bar**，
> 没有固定起始日期，完全由 `limit` 参数控制。例如 `limit=200` 返回最近 200 根 K 线。

### 直接使用数据源类

```python
from stock_api.stocks.kline import EastmoneyKline, TencentKline

# 腾讯（日/周/月K线，无频率限制）
klines = TencentKline.get_daily_kline("SH600000", limit=50)
klines = TencentKline.get_weekly_kline("SH600519")
klines = TencentKline.get_monthly_kline("SZ000001")

# 东方财富（日/周/月K线有限速，分钟K线稳定）
klines = EastmoneyKline.get_daily_kline("SH600000", limit=50)
klines = EastmoneyKline.get_minute_kline("SH600000", "30m", limit=100)
```



---

## 东方财富频率限制说明

东方财富的日/周/月历史K线接口对**连续请求**有频率限制，短时间内多次请求会收到
`Connection aborted` 错误。本库的处理策略：

- 每次日/周/月K线请求前自动加入 **1~3 秒随机延迟**
- 使用全局 `Session` 复用 TCP 连接
- 请求失败后自动重建 Session

如果需要批量拉取多只股票的历史K线，**优先使用腾讯数据源**，无需等待：

```python
codes = ["SH600000", "SH600519", "SZ000001", "SZ300750"]

# 推荐：腾讯，无延迟
klines_map = {code: TencentKline.get_daily_kline(code, limit=250) for code in codes}

# 备用：东方财富，每次请求自动延迟 1~3 秒
from stock_api.stocks.kline import EastmoneyKline
klines_map = {code: EastmoneyKline.get_daily_kline(code, limit=250) for code in codes}
```

---

## 命令行工具（CLI）

```bash
# 获取单只股票
stock-api get-stock SH510500

# 获取多只股票
stock-api get-stocks SH510500 SZ000651 SH600519

# 搜索股票
stock-api search 格力电器

# 指定数据源
stock-api get-stock SH600000 --source tencent
stock-api search 茅台 --source tencent

# 查看所有数据源状态
stock-api inspect-stock SH600000
```

输出均为格式化 JSON。

---

## 数据结构

### Stock（实时行情）

| 字段 | 类型 | 说明 |
|------|------|------|
| `code` | str | 股票代码（如 `SH600000`）|
| `name` | str | 股票名称 |
| `percent` | float | 涨跌幅（小数，`0.0123` = +1.23%）|
| `now` | float | 当前价格 |
| `low` | float | 今日最低价 |
| `high` | float | 今日最高价 |
| `yesterday` | float | 昨日收盘价 |
| `open` | float | 今日开盘价 |
| `volume` | float | 成交量（手）|
| `amount` | float | 成交额（元）|
| `amplitude` | float | 振幅 |
| `turnover` | float | 换手率 |
| `pe` | float | 市盈率（动 / TTM）|
| `pb` | float | 市净率 |
| `total_market_cap` | float | 总市值 |
| `circulating_market_cap` | float | 流通市值 |
| `raw` | any | 原始接口返回数据 |
| `source` | str | 数据来源 |

### Kline（K 线）

| 字段 | 类型 | 说明 |
|------|------|------|
| `date` | str | 日期（日K: `2024-05-20`，分钟K: `2024-05-20 09:30`）|
| `open` | float | 开盘价 |
| `close` | float | 收盘价 |
| `high` | float | 最高价 |
| `low` | float | 最低价 |
| `volume` | float | 成交量（手）|
| `source` | str | 数据来源 |

---

## 注意事项

- 本项目依赖各平台的公开行情接口，数据仅供学习和个人研究使用，请勿用于商业用途。
- 各平台接口持续变化，如遇请求失败，优先切换到腾讯数据源，或查看项目页面是否有更新。
- 分钟 K 线受限于平台政策，返回的历史长度通常在几百根 bar 以内。

---

## 致谢

本项目的接口设计和数据源选型深度参考了 [@zhangxiangliang](https://github.com/zhangxiangliang) 的 [stock-api](https://github.com/zhangxiangliang/stock-api)，感谢他的开源工作 🎉

---

## License

MIT
