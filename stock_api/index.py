from stock_api.stocks.tencent import Tencent
from stock_api.stocks.sina import Sina
from stock_api.stocks.eastmoney import Eastmoney
from stock_api.stocks.auto import Auto

__all__ = ["Tencent", "Sina", "Eastmoney", "Auto", "get_sources", "get_provider_capabilities"]


def get_sources():
    """返回所有可用数据源名称。"""
    return ["tencent", "sina", "eastmoney"]


def get_provider_capabilities():
    """返回各数据源的能力描述（对齐原版 stocks.getProviderCapabilities）。"""
    return {
        "tencent": {
            "get_stock": True, "get_stocks": True,
            "get_klines": True, "search_stocks": True, "inspect_stock": True,
            "markets": ["A", "HK", "US"],
        },
        "sina": {
            "get_stock": True, "get_stocks": True,
            "get_klines": False, "search_stocks": True, "inspect_stock": True,
            "markets": ["A", "HK", "US"],
            "note": "新浪 K 线接口已下线，get_klines 返回空",
        },
        "eastmoney": {
            "get_stock": True, "get_stocks": True,
            "get_klines": True, "search_stocks": True, "inspect_stock": True,
            "markets": ["A", "HK", "US"],
            "note": "分钟 K 线仅东方财富支持",
        },
    }
