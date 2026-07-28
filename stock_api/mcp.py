"""stock-api-python 的 MCP server。

让支持 MCP 的 AI 客户端（Claude Code / Cursor / Cline / 任意 MCP 客户端）
直接调用本库查询行情、K 线、搜索与诊断。

运行方式（stdio，默认）：
    python -m stock_api.mcp

在支持 MCP 的客户端里配置（把 python 换成你的解释器路径）：
    {
      "mcpServers": {
        "stock-api": {
          "command": "python",
          "args": ["-m", "stock_api.mcp"]
        }
      }
    }

可用工具：
    get_stock     获取单只股票实时行情
    get_stocks    批量获取股票实时行情
    get_klines    获取 K 线数据
    search_stocks 按关键词搜索股票
    inspect_stock 诊断某只股票在各数据源的可用情况
"""

from typing import List, Optional

from mcp.server.fastmcp import FastMCP
from stock_api.index import Tencent, Sina, Eastmoney, Auto

mcp = FastMCP("stock-api-python")

_SOURCES = {
    "auto": Auto,
    "tencent": Tencent,
    "sina": Sina,
    "eastmoney": Eastmoney,
}


def _resolve_source(source: str):
    return _SOURCES.get((source or "auto").lower(), Auto)


def _to_dict(obj):
    return obj.to_dict() if hasattr(obj, "to_dict") else obj


@mcp.tool()
def get_stock(code: str, source: str = "auto") -> dict:
    """获取单只股票实时行情。

    Args:
        code: 股票代码，如 SH600519 / SZ000651 / HK00700 / USAAPL
        source: auto（默认，自动兜底）| tencent | sina | eastmoney
    """
    stock = _resolve_source(source).get_stock(code)
    return _to_dict(stock)


@mcp.tool()
def get_stocks(codes: List[str], source: str = "auto") -> List[dict]:
    """批量获取股票实时行情。

    Args:
        codes: 股票代码列表，如 ["SH600519", "SZ000651"]
        source: auto（默认）| tencent | sina | eastmoney
    """
    return [_to_dict(s) for s in _resolve_source(source).get_stocks(codes)]


@mcp.tool()
def get_klines(
    code: str,
    period: str = "day",
    adjust: str = "none",
    count: int = 120,
    source: str = "auto",
) -> List[dict]:
    """获取 K 线数据。

    Args:
        code: 股票代码，如 SH600519
        period: day | week | month | 1m | 5m | 15m | 30m | 60m
        adjust: none（不复权，默认）| qfq（前复权）| hfq（后复权）
        count: 返回条数，默认 120
        source: auto（默认）| tencent | sina | eastmoney
    """
    klines = _resolve_source(source).get_klines(
        code, period=period, adjust=adjust, count=count
    )
    return [_to_dict(k) for k in klines]


@mcp.tool()
def search_stocks(keyword: str, source: str = "auto") -> List[dict]:
    """按关键词搜索股票。

    Args:
        keyword: 搜索关键词，如 "贵州茅台" / "格力电器"
        source: auto（默认）| tencent | sina | eastmoney
    """
    return [_to_dict(s) for s in _resolve_source(source).search_stocks(keyword)]


@mcp.tool()
def inspect_stock(code: str, source: str = "auto") -> dict:
    """诊断某只股票在各数据源的可用情况（自动兜底过程可视化）。

    Args:
        code: 股票代码，如 SH600519
        source: auto（默认）| tencent | sina | eastmoney
    """
    return _resolve_source(source).inspect_stock(code)


def main():
    mcp.run()


if __name__ == "__main__":
    main()
