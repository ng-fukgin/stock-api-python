import requests
import time
import random
from typing import List, Dict, Any, Optional
from stock_api.stocks.shared import StockProvider, normalize_codes, create_missing_stock
from stock_api.utils.stock import Stock
from stock_api.utils.constants import COMMON_SH, COMMON_SZ, COMMON_HK, COMMON_US, DEFAULT_NUMBER, DEFAULT_STRING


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
    percent_val = number_value(get_val(["f170", "f3"]))

    percent = percent_val / 100 if percent_val else (now / yesterday - 1 if now and yesterday else DEFAULT_NUMBER)

    return Stock(
        code=code.upper(),
        name=str(quote.get("f58") or quote.get("f14") or DEFAULT_STRING),
        percent=percent,
        now=now,
        low=number_value(get_val(["f45", "f16"])),
        high=number_value(get_val(["f44", "f15"])),
        yesterday=yesterday
    )


def transform_eastmoney_code(code: str) -> str:
    """将统一代码转换为东方财富的 secid（市场编号.纯代码）。

    沪 A -> 1.x，深 A -> 0.x，港股 -> 116.x，美股 -> 105.x。
    """
    code = code.upper()
    if code.startswith(COMMON_SH):
        return f"1.{code[len(COMMON_SH):]}"
    if code.startswith(COMMON_SZ):
        return f"0.{code[len(COMMON_SZ):]}"
    if code.startswith(COMMON_HK):
        return f"116.{code[len(COMMON_HK):]}"
    if code.startswith(COMMON_US):
        return f"105.{code[len(COMMON_US):]}"
    return code


# 市场编号 -> 统一代码前缀（用于把返回行映射回输入代码）
_MARKET_TO_PREFIX = {
    1: COMMON_SH,
    0: COMMON_SZ,
    116: COMMON_HK,
    105: COMMON_US,
}

# 东方财富行情接口有两个可用域名：push2delay 限速更宽松，优先使用；
# push2 作为兜底。任一阵亡（502/超时）自动切换到另一个。
_QUOTE_HOSTS = [
    "https://push2delay.eastmoney.com/api/qt/ulist.np/get",
    "https://push2.eastmoney.com/api/qt/ulist.np/get",
]

# 接口公共参数（ut 为东方财富公开 token，invt/fltt 为固定取值）
_QUOTE_COMMON_PARAMS = {
    "fltt": 2,
    "invt": 2,
    "ut": "fa5fd1943c7b386f172d6893dbfba10b",
}


class EastmoneyProvider:
    def __init__(self):
        self.source = "eastmoney"
        # f13 为市场编号，用于把返回行映射回输入代码
        self.quote_fields = "f12,f13,f14,f2,f3,f15,f16,f18"
        self.suggest_token = "D43BF722C8E33BDC906FB84D85E326E8"
        self.headers = {
            "Accept": "application/json,text/plain,*/*",
            "Referer": "https://quote.eastmoney.com/",
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
        }

    def get_stocks(self, codes: List[str]) -> List[Stock]:
        """批量获取行情。

        关键修复：把「每只股票一次请求」改为「一次性批量请求」
        （多个 secid 用逗号拼到同一个 URL），大幅减少请求次数，
        从根本上规避东方财富的频控。任一域名被限流时自动退避重试。
        """
        normalized_codes = normalize_codes(codes)
        if not normalized_codes:
            return []

        rows_by_code = self._fetch_batch(normalized_codes)

        stocks = []
        for code in normalized_codes:
            row = rows_by_code.get(code)
            if row:
                stock = parse_eastmoney_stock(code, row)
                stock.source = self.source
                stocks.append(stock)
            else:
                stocks.append(create_missing_stock(code))
        return stocks

    def _fetch_batch(self, normalized_codes: List[str]) -> Dict[str, Dict[str, Any]]:
        """返回 {统一代码: 行情行}。失败时返回空字典。"""
        secid_to_code = {transform_eastmoney_code(c): c for c in normalized_codes}
        if not secid_to_code:
            return {}

        secid_str = ",".join(secid_to_code.keys())
        params = dict(_QUOTE_COMMON_PARAMS, secids=secid_str, fields=self.quote_fields)

        last_err: Optional[str] = None
        for attempt in range(3):
            for host in _QUOTE_HOSTS:
                try:
                    resp = requests.get(host, params=params, headers=self.headers, timeout=8)
                    if resp.status_code != 200:
                        last_err = f"HTTP {resp.status_code}"
                        continue
                    data = resp.json()
                    diff = (data.get("data") or {}).get("diff")
                    if not diff:
                        last_err = "empty diff"
                        continue
                    rows = list(diff.values()) if isinstance(diff, dict) else diff

                    result: Dict[str, Dict[str, Any]] = {}
                    for row in rows:
                        f12 = row.get("f12")
                        f13 = row.get("f13")
                        if f12 is None or f13 is None:
                            continue
                        code = secid_to_code.get(f"{f13}.{f12}")
                        if code:
                            result[code] = row
                    if result:
                        return result
                    last_err = "no matching row"
                except Exception as e:
                    last_err = str(e)
            # 整轮失败，退避后重试（指数退避 + 随机抖动）
            time.sleep(min(2 ** attempt, 4) + random.uniform(0, 1))

        if last_err:
            # 便于排查，但不抛出，交给上层兜底
            print(f"[Eastmoney] batch failed after retries: {last_err}")
        return {}

    def get_stock(self, code: str) -> Stock:
        stocks = self.get_stocks([code])
        return stocks[0] if stocks else create_missing_stock(code)

    def search_stocks(self, key: str) -> List[Stock]:
        from urllib.parse import quote
        url = f"https://searchapi.eastmoney.com/api/suggest/get?input={quote(key)}&type=14&token={self.suggest_token}"
        try:
            response = requests.get(url, headers=self.headers, timeout=8)
            data = response.json()
        except Exception:
            return []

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

        if not code:
            return ""
        # 扩展港股(116)/美股(105)映射
        if str(market) == "1":
            return f"{COMMON_SH}{code}"
        if str(market) == "0":
            return f"{COMMON_SZ}{code}"
        if str(market) == "116":
            return f"{COMMON_HK}{code}"
        if str(market) == "105":
            return f"{COMMON_US}{code}"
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

    def get_klines(self, code: str, period: str = "day", adjust: str = "none", count: int = 120):
        """获取 K 线（统一入口）。详见 stock_api.stocks.kline.get_klines。"""
        from stock_api.stocks import kline as kline_mod
        return kline_mod.get_klines(
            code, period=period, adjust=adjust, count=count, source="eastmoney"
        )


Eastmoney = EastmoneyProvider()
