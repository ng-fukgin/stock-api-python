import requests
from typing import List, Callable, Optional, Protocol, Dict, Any
from stock_api.utils.stock import Stock
from stock_api.utils.constants import DEFAULT_STRING, DEFAULT_NUMBER, COMMON_SH, COMMON_SZ, COMMON_HK, COMMON_US

class CodeTransform(Protocol):
    def transform(self, code: str) -> str: ...
    def transforms(self, codes: List[str]) -> List[str]: ...

class QuoteConfig:
    def __init__(self, 
                 code_transform: CodeTransform, 
                 delimiter: str, 
                 encoding: str, 
                 get_url: Callable[[List[str]], str], 
                 is_missing: Callable[[str, str], bool], 
                 parse_stock: Callable[[str, List[str]], Stock],
                 headers: Optional[Dict[str, str]] = None):
        self.code_transform = code_transform
        self.delimiter = delimiter
        self.encoding = encoding
        self.get_url = get_url
        self.is_missing = is_missing
        self.parse_stock = parse_stock
        self.headers = headers or {
            "Accept": "*/*",
            "User-Agent": "Mozilla/5.0 (compatible; stock-api/2.0)"
        }

class SearchConfig:
    def __init__(self, 
                 encoding: str, 
                 get_url: Callable[[str], str], 
                 parse_codes: Callable[[str], List[str]],
                 headers: Optional[Dict[str, str]] = None):
        self.encoding = encoding
        self.get_url = get_url
        self.parse_codes = parse_codes
        self.headers = headers or {
            "Accept": "*/*",
            "User-Agent": "Mozilla/5.0 (compatible; stock-api/2.0)"
        }

def normalize_codes(codes: List[str]) -> List[str]:
    return list(dict.fromkeys(filter(None, codes)))

class SimpleCodeTransform:
    def __init__(self, output_prefixes: Dict[str, str], format_output: Optional[Callable[[str, str], str]] = None):
        self.output_prefixes = output_prefixes
        self.format_output = format_output

    def transform(self, code: str) -> str:
        for prefix, output_prefix in self.output_prefixes.items():
            if code.startswith(prefix):
                market = prefix
                code_part = code[len(prefix):]
                if self.format_output:
                    code_part = self.format_output(market, code_part)
                return output_prefix + code_part
        return code

    def transforms(self, codes: List[str]) -> List[str]:
        return [self.transform(code) for code in codes]

def create_missing_stock(code: str) -> Stock:
    return Stock(code=code)

def split_rows(body: str) -> List[str]:
    return [row for row in body.split(";\n") if row]

def get_assigned_value(row: str) -> str:
    if "=" not in row:
        return ""
    return row.split("=", 1)[1]

def get_delimited_params(row: str, delimiter: str) -> List[str]:
    value = get_assigned_value(row)
    return value.replace('"', '').split(delimiter)

class StockProvider:
    def __init__(self, source: str, quote: QuoteConfig, search: SearchConfig):
        self.source = source
        self.quote = quote
        self.search = search

    def get_stocks(self, codes: List[str]) -> List[Stock]:
        normalized_codes = normalize_codes(codes)
        if not normalized_codes:
            return []

        api_codes = self.quote.code_transform.transforms(normalized_codes)
        url = self.quote.get_url(api_codes)
        
        response = requests.get(url, headers=self.quote.headers)
        response.encoding = self.quote.encoding
        body = response.text
        
        rows = split_rows(body)
        
        stocks = []
        for i, code in enumerate(normalized_codes):
            api_code = api_codes[i]
            # Find the row that contains the api_code
            row = next((r for r in rows if api_code in r), "")
            
            if self.quote.is_missing(row, api_code):
                stocks.append(create_missing_stock(code))
            else:
                params = get_delimited_params(row, self.quote.delimiter)
                stock = self.quote.parse_stock(code, params)
                stock.source = self.source
                stocks.append(stock)
        return stocks

    def get_stock(self, code: str) -> Stock:
        stocks = self.get_stocks([code])
        return stocks[0] if stocks else create_missing_stock(code)

    def search_stocks(self, key: str) -> List[Stock]:
        url = self.search.get_url(key)
        response = requests.get(url, headers=self.search.headers)
        response.encoding = self.search.encoding
        body = response.text
        
        codes = self.search.parse_codes(body)
        return self.get_stocks(codes)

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

    def get_klines(self, code: str, period: str = "day", adjust: str = "none", count: int = 120):
        """获取 K 线（统一入口）。详见 stock_api.stocks.kline.get_klines。"""
        from stock_api.stocks import kline as kline_mod
        return kline_mod.get_klines(
            code, period=period, adjust=adjust, count=count, source=self.source
        )
