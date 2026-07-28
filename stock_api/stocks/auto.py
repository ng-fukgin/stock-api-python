from typing import List, Dict, Any, Optional
from stock_api.stocks.tencent import Tencent
from stock_api.stocks.sina import Sina
from stock_api.stocks.eastmoney import Eastmoney
from stock_api.utils.stock import Stock
from stock_api.utils.constants import DEFAULT_STRING, DEFAULT_NUMBER

PROVIDERS = [
    {"name": "tencent", "api": Tencent},
    {"name": "sina", "api": Sina},
    {"name": "eastmoney", "api": Eastmoney},
]

class AutoProvider:
    def __init__(self, providers=PROVIDERS):
        self.providers = providers

    def get_stock(self, code: str) -> Stock:
        inspection = self.inspect_stock(code)
        return Stock(**inspection["stock"]) if inspection["stock"] else Stock(code=code)

    def get_stocks(self, codes: List[str]) -> List[Stock]:
        return [self.get_stock(code) for code in codes]

    def search_stocks(self, key: str) -> List[Stock]:
        for provider in self.providers:
            try:
                stocks = provider["api"].search_stocks(key)
                available_stocks = [s for s in stocks if s.name != DEFAULT_STRING]
                if available_stocks:
                    return available_stocks
            except Exception:
                continue
        return []

    def inspect_stock(self, code: str) -> Dict[str, Any]:
        sources = []
        selected_stock = None
        selected_source = "base"

        for provider in self.providers:
            inspection = provider["api"].inspect_stock(code)
            sources.append(inspection)

            if selected_stock is None and inspection["status"] == "success" and inspection["stock"]:
                selected_stock = inspection["stock"]
                selected_source = inspection["source"]

        if selected_stock is None:
            selected_stock = Stock(code=code).to_dict()

        return {
            "code": code,
            "source": selected_source,
            "stock": selected_stock,
            "sources": sources
        }

    def get_klines(self, code: str, period: str = "day", adjust: str = "none", count: int = 120):
        """获取 K 线（统一入口，腾讯 -> 东方财富 兜底）。"""
        from stock_api.stocks import kline as kline_mod
        return kline_mod.get_klines(
            code, period=period, adjust=adjust, count=count, source="auto"
        )

Auto = AutoProvider()
