# SKILL.md — AI Agent 快速上手指南

`stock-api-python` 是一个纯 Python 的股票行情与 K 线数据库，仅依赖 `requests`。

## 安装（源码）

```bash
git clone https://github.com/ng-fukgin/stock-api-python.git
cd stock-api-python
pip install -e .
```

## 核心用法（5 行代码）

```python
from stock_api.index import Auto
from stock_api.stocks.kline import get_daily_kline

# 实时行情
stock = Auto.get_stock("SH600519")
print(f"{stock.name}: ¥{stock.now} ({stock.percent:+.2%})")

# K 线数据
klines = get_daily_kline("SH600519", limit=120)
for k in klines[-5:]:
    print(k.to_dict())
```

## 股票代码格式

- A 股：`SH600000`（上海）、`SZ300750`（深圳）
- 港股：`HK00700`
- 美股：`USAAPL`

## 常用命令行

```bash
stock-api get-stock SH600519              # 单只股票
stock-api get-stocks SH600519 SZ300750     # 多只股票
stock-api get-klines SH600519 --period day --count 120   # K 线
stock-api search 茅台                     # 搜索
stock-api inspect-stock SH600519           # 查看所有数据源状态
```

## MCP Server（推荐给 AI 客户端）

让 Claude Code / Cursor / Cline 等 MCP 客户端直接调用本库：

```bash
pip install -e ".[mcp]" && python -m stock_api.mcp
```

客户端配置：

```json
{
  "mcpServers": {
    "stock-api": { "command": "python", "args": ["-m", "stock_api.mcp"] }
  }
}
```

提供的工具：`get_stock` / `get_stocks` / `get_klines` / `search_stocks` / `inspect_stock`。

## 统一 K 线入口

```python
from stock_api.stocks.kline import get_klines

klines = get_klines("SH600519", period="day", adjust="none", count=120)
klines = get_klines("SH600519", period="week", source="tencent")
klines = get_klines("SH600519", period="5m", source="eastmoney")  # 分钟仅东方财富
```

## 数据源说明

| 数据源 | 实时行情（A/港/美） | K 线（日/周/月） | 分钟 K 线 | 备注 |
|--------|:----:|:----:|:----:|------|
| 腾讯 | ✅ | ✅ 无限制 | ❌ | **推荐首选** |
| 东方财富 | ✅（批量 + push2delay 规避限速） | ✅（日/周/月有节流） | ✅ 稳定 | — |
| 新浪 | ✅（偶发被拦） | ❌ 已下线 | ❌ | 仅作为实时行情最后兜底 |

## 更多信息

完整文档：[README.md](https://github.com/ng-fukgin/stock-api-python/blob/main/README.md)
示例脚本：[examples/](https://github.com/ng-fukgin/stock-api-python/tree/main/examples)

## 注意事项

- 数据仅供学习和个人研究使用，请勿用于商业用途。
- 各平台接口持续变化，如遇失败优先切换到腾讯数据源。
