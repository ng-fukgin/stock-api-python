from typing import List
from stock_api.stocks.shared import StockProvider, QuoteConfig, SearchConfig, SimpleCodeTransform, normalize_codes
from stock_api.utils.stock import Stock
from stock_api.utils.constants import COMMON_SH, COMMON_SZ, COMMON_HK, COMMON_US, DEFAULT_NUMBER

def parse_tencent_stock(code: str, params: List[str]) -> Stock:
    def number_at(index: int) -> float:
        try:
            return float(params[index]) if index < len(params) and params[index] else DEFAULT_NUMBER
        except (ValueError, IndexError):
            return DEFAULT_NUMBER

    now = number_at(3)
    yesterday = number_at(4)
    
    return Stock(
        code=code.upper(),
        name=params[1] if len(params) > 1 else "---",
        percent=now / yesterday - 1 if now and yesterday else DEFAULT_NUMBER,
        now=now,
        low=number_at(34),
        high=number_at(33),
        yesterday=yesterday,
        open=number_at(5),
        volume=number_at(6),
        amount=number_at(37),
        turnover=number_at(38),
        pe=number_at(39),
        pb=number_at(40),
        amplitude=number_at(43),
        circulating_market_cap=number_at(44),
        total_market_cap=number_at(45),
        raw=params
    )

TencentCodeTransform = SimpleCodeTransform(
    output_prefixes={
        COMMON_SH: "sh",
        COMMON_SZ: "sz",
        COMMON_HK: "hk",
        COMMON_US: "us"
    },
    format_output=lambda market, code: code.upper() if market in [COMMON_HK, COMMON_US] else code
)

def get_tencent_url(api_codes: List[str]) -> str:
    return f"https://qt.gtimg.cn/q={','.join(api_codes)}"

def tencent_is_missing(row: str, api_code: str) -> bool:
    return api_code not in row

def get_tencent_search_url(key: str) -> str:
    from urllib.parse import quote
    return f"https://smartbox.gtimg.cn/s3/?v=2&t=all&c=1&q={quote(key)}"

def parse_tencent_codes(body: str) -> List[str]:
    rows = body.replace('v_hint="', '').replace('"', '').split('^')
    codes = []
    for row in rows:
        if not row: continue
        parts = row.split('~')
        if len(parts) < 2: continue
        market_type, code = parts[0], parts[1]
        
        if market_type == "sz":
            codes.append(COMMON_SZ + code)
        elif market_type == "sh":
            codes.append(COMMON_SH + code)
        elif market_type == "hk":
            codes.append(COMMON_HK + code)
        elif market_type == "us":
            codes.append(COMMON_US + code.split('.')[0].upper())
    return normalize_codes(codes)

Tencent = StockProvider(
    source="tencent",
    quote=QuoteConfig(
        code_transform=TencentCodeTransform,
        delimiter="~",
        encoding="gbk",
        get_url=get_tencent_url,
        is_missing=tencent_is_missing,
        parse_stock=parse_tencent_stock
    ),
    search=SearchConfig(
        encoding="gbk",
        get_url=get_tencent_search_url,
        parse_codes=parse_tencent_codes
    )
)
