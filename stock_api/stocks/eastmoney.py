import requests
from typing import List, Dict, Any, Optional
from stock_api.stocks.shared import StockProvider, normalize_codes, create_missing_stock
from stock_api.utils.stock import Stock
from stock_api.utils.constants import COMMON_SH, COMMON_SZ, DEFAULT_NUMBER, DEFAULT_STRING

def number_value(value: Any) -> float:
    if value is None or value == "-":
        return DEFAULT_NUMBER
    try:
        return float(value)
    except (ValueError, TypeError):
        return DEFAULT_NUMBER

def parse_eastmoney_stock(code: str, quote: Dict[str, Any]) -> Stock:
    def get_val(keys: List[str]):
        for key in keys:
            if key in quote:
                return quote[key]
        return None

    now = number_value(get_val(["f43", "f2"]))
    yesterday = number_value(get_val(["f60", "f18"]))
    percent_val = number_value(get_val(["f3"]))
    
    percent = percent_val / 100 if percent_val != DEFAULT_NUMBER else (now / yesterday - 1 if now and yesterday else DEFAULT_NUMBER)
    
    return Stock(
        code=code.upper(),
        name=str(quote.get("f58") or quote.get("f14") or DEFAULT_STRING),
        percent=percent,
        now=now,
        low=number_value(get_val(["f45", "f16"])),
        high=number_value(get_val(["f44", "f15"])),
        yesterday=yesterday,
        open=number_value(get_val(["f17", "f46"])),
        volume=number_value(get_val(["f5", "f47"])),
        amount=number_value(get_val(["f6", "f48"])),
        amplitude=number_value(get_val(["f7", "f49"])),
        turnover=number_value(get_val(["f8", "f50"])),
        pe=number_value(get_val(["f9", "f51"])),
        pb=number_value(get_val(["f10", "f52"])),
        total_market_cap=number_value(get_val(["f20", "f53"])),
        circulating_market_cap=number_value(get_val(["f21", "f54"])),
        raw=quote
    )

def transform_eastmoney_code(code: str) -> str:
    code = code.upper()
    if code.startswith(COMMON_SH):
        return f"1.{code[len(COMMON_SH):]}"
    if code.startswith(COMMON_SZ):
        return f"0.{code[len(COMMON_SZ):]}"
    return code

class EastmoneyProvider:
    def __init__(self):
        self.source = "eastmoney"
        self.quote_fields = "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f62,f115,f128,f140,f141,f152"
        self.suggest_token = "D43BF722C8E33BDC906FB84D85E326E8"
        self.headers = {
            "Accept": "application/json,text/plain,*/*",
            "Referer": "https://quote.eastmoney.com/",
            "User-Agent": "Mozilla/5.0 (compatible; stock-api/2.0)"
        }

    def get_stocks(self, codes: List[str]) -> List[Stock]:
        normalized_codes = normalize_codes(codes)
        if not normalized_codes:
            return []
        
        stocks = []
        for code in normalized_codes:
            stocks.append(self._fetch_one_stock(code))
        return stocks

    def _fetch_one_stock(self, code: str) -> Stock:
        try:
            api_code = transform_eastmoney_code(code)
            url = f"https://push2.eastmoney.com/api/qt/ulist.np/get?fltt=2&secids={api_code}&fields={self.quote_fields}"
            response = requests.get(url, headers=self.headers)
            data = response.json()
            
            diff = data.get("data", {}).get("diff", [])
            if isinstance(diff, dict):
                rows = list(diff.values())
            else:
                rows = diff
                
            if not rows or not rows[0].get("f12"):
                return create_missing_stock(code)
            
            stock = parse_eastmoney_stock(code, rows[0])
            stock.source = self.source
            return stock
        except Exception:
            return create_missing_stock(code)

    def get_stock(self, code: str) -> Stock:
        return self._fetch_one_stock(code)

    def search_stocks(self, key: str) -> List[Stock]:
        from urllib.parse import quote
        url = f"https://searchapi.eastmoney.com/api/suggest/get?input={quote(key)}&type=14&token={self.suggest_token}"
        response = requests.get(url, headers=self.headers)
        data = response.json()
        
        items = data.get("QuotationCodeTable", {}).get("Data", [])
        codes = []
        for item in items:
            code = self._parse_suggest_code(item)
            if code:
                codes.append(code)
        
        return self.get_stocks(codes)

    def _parse_suggest_code(self, item: Dict[str, Any]) -> str:
        quote_id = item.get("QuoteID", "")
        code = item.get("Code") or (quote_id.split(".")[1] if "." in quote_id else "")
        market = item.get("MktNum") or (quote_id.split(".")[0] if "." in quote_id else "")
        
        if not code: return ""
        if market == "1": return f"{COMMON_SH}{code}"
        if market == "0": return f"{COMMON_SZ}{code}"
        return ""

    def inspect_stock(self, code: str) -> Dict[str, Any]:
        try:
            stock = self.get_stock(code)
            status = "success" if stock.name != DEFAULT_STRING else "empty"
            return {
                "code": code,
                "source": self.source,
                "status": status,
                "stock": stock.to_dict() if status == "success" else None
            }
        except Exception as e:
            return {
                "code": code,
                "source": self.source,
                "status": "error",
                "error": str(e)
            }

Eastmoney = EastmoneyProvider()
