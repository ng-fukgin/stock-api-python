from typing import List, Dict
from stock_api.stocks.shared import StockProvider, QuoteConfig, SearchConfig, SimpleCodeTransform, normalize_codes, get_assigned_value
from stock_api.utils.stock import Stock
from stock_api.utils.constants import COMMON_SH, COMMON_SZ, COMMON_HK, COMMON_US, DEFAULT_NUMBER, DEFAULT_STRING

FIELD_MAP = {
    COMMON_SH: {"name": 0, "now": 3, "low": 5, "high": 4, "yesterday": 2, "open": 1, "volume": 8, "amount": 9},
    COMMON_SZ: {"name": 0, "now": 3, "low": 5, "high": 4, "yesterday": 2, "open": 1, "volume": 8, "amount": 9},
    COMMON_HK: {"name": 1, "now": 6, "low": 5, "high": 4, "yesterday": 3},
    COMMON_US: {"name": 0, "now": 1, "low": 7, "high": 6, "yesterday": 26},
}

def parse_sina_stock(code: str, params: List[str]) -> Stock:
    market = code[:2]
    fields = FIELD_MAP.get(market)
    
    def number_at(index: int) -> float:
        try:
            return float(params[index]) if index < len(params) and params[index] else DEFAULT_NUMBER
        except (ValueError, IndexError):
            return DEFAULT_NUMBER

    def string_at(index: int) -> str:
        return params[index] if index < len(params) else DEFAULT_STRING

    if not fields:
        return Stock(code=code.upper())

    now = number_at(fields["now"])
    yesterday = number_at(fields["yesterday"])
    
    return Stock(
        code=code.upper(),
        name=string_at(fields["name"]),
        percent=now / yesterday - 1 if now and yesterday else DEFAULT_NUMBER,
        now=now,
        low=number_at(fields["low"]),
        high=number_at(fields["high"]),
        yesterday=yesterday,
        open=number_at(fields.get("open", -1)) if "open" in fields else DEFAULT_NUMBER,
        volume=number_at(fields.get("volume", -1)) if "volume" in fields else DEFAULT_NUMBER,
        amount=number_at(fields.get("amount", -1)) if "amount" in fields else DEFAULT_NUMBER,
        raw=params
    )

SinaCodeTransform = SimpleCodeTransform(
    output_prefixes={
        COMMON_SH: "sh",
        COMMON_SZ: "sz",
        COMMON_HK: "hk",
        COMMON_US: "gb_"
    },
    format_output=lambda market, code: code.lower() if market == COMMON_US else code
)

REFERER_HEADER = {"Referer": "https://finance.sina.com.cn/"}

def get_sina_url(api_codes: List[str]) -> str:
    return f"https://hq.sinajs.cn/list={','.join(api_codes)}"

def sina_is_missing(row: str, api_code: str) -> bool:
    return get_assigned_value(row) == '""'

def get_sina_search_url(key: str) -> str:
    from urllib.parse import quote
    return f"http://suggest3.sinajs.cn/suggest/type=2&key={quote(key)}"

def parse_sina_codes(body: str) -> List[str]:
    body = body.replace('var suggestvalue="', '').replace('";', '')
    if not body: return []
    rows = body.split(';')
    codes = []
    for row in rows:
        if not row: continue
        code = row.split(',')[0]
        if code.startswith("us"):
            codes.append(COMMON_US + code[2:])
        elif code.startswith("sz"):
            codes.append(COMMON_SZ + code[2:])
        elif code.startswith("sh"):
            codes.append(COMMON_SH + code[2:])
        elif code.startswith("hk"):
            codes.append(COMMON_HK + code[2:])
        elif code.startswith("of"):
            fund_code = code[2:]
            codes.append(COMMON_SZ + fund_code)
            codes.append(COMMON_SH + fund_code)
    return normalize_codes(codes)

Sina = StockProvider(
    source="sina",
    quote=QuoteConfig(
        code_transform=SinaCodeTransform,
        delimiter=",",
        encoding="gb18030",
        get_url=get_sina_url,
        is_missing=sina_is_missing,
        parse_stock=parse_sina_stock,
        headers=REFERER_HEADER
    ),
    search=SearchConfig(
        encoding="gb18030",
        get_url=get_sina_search_url,
        parse_codes=parse_sina_codes,
        headers=REFERER_HEADER
    )
)
