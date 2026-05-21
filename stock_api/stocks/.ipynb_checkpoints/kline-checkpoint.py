from dataclasses import dataclass
from typing import List, Optional
import re
import requests

from stock_api.utils.constants import COMMON_SH, COMMON_SZ, COMMON_HK, COMMON_US

# K线周期常量
KLINE_TYPE_DAILY = "daily"
KLINE_TYPE_WEEKLY = "weekly"
KLINE_TYPE_MONTHLY = "monthly"
KLINE_TYPE_1M = "1m"
KLINE_TYPE_5M = "5m"
KLINE_TYPE_15M = "15m"
KLINE_TYPE_30M = "30m"
KLINE_TYPE_60M = "60m"

# 东方财富K线周期参数
KLINE_PERIOD_DAILY = 101
KLINE_PERIOD_WEEKLY = 102
KLINE_PERIOD_MONTHLY = 103
KLINE_PERIOD_1MIN = 1
KLINE_PERIOD_5MIN = 5
KLINE_PERIOD_15MIN = 15
KLINE_PERIOD_30MIN = 30
KLINE_PERIOD_60MIN = 60

KLINE_PERIOD_MAP = {
    KLINE_TYPE_DAILY: KLINE_PERIOD_DAILY,
    KLINE_TYPE_WEEKLY: KLINE_PERIOD_WEEKLY,
    KLINE_TYPE_MONTHLY: KLINE_PERIOD_MONTHLY,
    KLINE_TYPE_1M: KLINE_PERIOD_1MIN,
    KLINE_TYPE_5M: KLINE_PERIOD_5MIN,
    KLINE_TYPE_15M: KLINE_PERIOD_15MIN,
    KLINE_TYPE_30M: KLINE_PERIOD_30MIN,
    KLINE_TYPE_60M: KLINE_PERIOD_60MIN,
}

@dataclass
class Kline:
    """K线数据"""
    date: str
    open: float
    close: float
    high: float
    low: float
    volume: float
    source: Optional[str] = None

    def to_dict(self):
        return {
            "date": self.date,
            "open": self.open,
            "close": self.close,
            "high": self.high,
            "low": self.low,
            "volume": self.volume,
            "source": self.source,
        }


def safe_float(val) -> float:
    """安全转换为浮点数"""
    try:
        f = float(val)
        return f if f != -1 else 0.0
    except (ValueError, TypeError):
        return 0.0


def parse_kline_item(item: str) -> Optional[Kline]:
    """解析东方财富格式 K 线数据项（逗号分隔）"""
    try:
        parts = item.split(",")
        if len(parts) < 6:
            return None
        return Kline(
            date=parts[0],
            open=safe_float(parts[1]),
            close=safe_float(parts[2]),
            high=safe_float(parts[3]),
            low=safe_float(parts[4]),
            volume=safe_float(parts[5]),
        )
    except Exception:
        return None


def parse_kline_data(raw_data: List[str]) -> List[Kline]:
    """解析东方财富 K 线数据列表"""
    klines = []
    for item in raw_data:
        kline = parse_kline_item(item)
        if kline:
            klines.append(kline)
    return klines


def code_to_secid(code: str) -> str:
    """将股票代码转换为东方财富的 secid（市场编号.纯代码）"""
    if code.startswith(COMMON_SH):
        return f"1.{code[2:]}"
    elif code.startswith(COMMON_SZ):
        return f"0.{code[2:]}"
    elif code.startswith(COMMON_HK):
        return f"116.{code[2:]}"
    elif code.startswith(COMMON_US):
        return f"105.{code[2:]}"
    return ""


def code_to_163(code: str) -> str:
    """将股票代码转换为网易格式（0=SH，1=SZ）"""
    if code.startswith(COMMON_SH):
        return f"0{code[2:]}"
    elif code.startswith(COMMON_SZ):
        return f"1{code[2:]}"
    return ""


def code_to_sina(code: str) -> str:
    """将股票代码转换为新浪格式（sh/sz/hk/us 前缀）"""
    if code.startswith(COMMON_SH):
        return f"sh{code[2:]}"
    elif code.startswith(COMMON_SZ):
        return f"sz{code[2:]}"
    elif code.startswith(COMMON_HK):
        return f"hk{code[2:]}"
    elif code.startswith(COMMON_US):
        return f"us{code[2:].lower()}"
    return ""


# ==================== 公共请求头 ====================
_BASE_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


# ==================== 东方财富K线 ====================
class EastmoneyKline:
    """东方财富K线数据源"""

    BASE_URL = "https://push2his.eastmoney.com/api/qt/stock/kline/get"

    # 修复1: 东方财富需要完整 UA + Host + Referer，否则返回 Connection aborted
    HEADERS = {
        "User-Agent": _BASE_UA,
        "Referer": "https://quote.eastmoney.com/",
        "Host": "push2his.eastmoney.com",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9",
    }

    @classmethod
    def get_kline(cls, code: str, klt: int = KLINE_PERIOD_DAILY, limit: int = 100) -> List[Kline]:
        secid = code_to_secid(code)
        if not secid:
            return []

        params = {
            "secid": secid,
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
            "klt": klt,
            "fqt": 1,
            "end": "20500101",
            "lmt": limit,
        }

        try:
            response = requests.get(
                cls.BASE_URL, params=params, headers=cls.HEADERS, timeout=15
            )
            response.raise_for_status()
            data = response.json()
            # data["data"] 可能为 None（非交易品种）
            klines_data = (data.get("data") or {}).get("klines") or []
            klines = parse_kline_data(klines_data)
            for k in klines:
                k.source = "eastmoney"
            return klines
        except Exception as e:
            print(f"EastmoneyKline error: {e}")

        return []

    @classmethod
    def get_daily_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        return cls.get_kline(code, KLINE_PERIOD_DAILY, limit)

    @classmethod
    def get_weekly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        return cls.get_kline(code, KLINE_PERIOD_WEEKLY, limit)

    @classmethod
    def get_monthly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        return cls.get_kline(code, KLINE_PERIOD_MONTHLY, limit)

    @classmethod
    def get_minute_kline(cls, code: str, minute_type: str = "5m", limit: int = 100) -> List[Kline]:
        klt = KLINE_PERIOD_MAP.get(minute_type, KLINE_PERIOD_5MIN)
        return cls.get_kline(code, klt, limit)


# ==================== 网易财经K线 ====================
class NetEaseKline:
    """
    网易财经K线数据源（日K线）
    修复2: 旧域名 quotes.money.163.com 已停用，改用 api.money.126.net
    """

    BASE_URL = "https://api.money.126.net/data/feed/{code},money.api"

    HEADERS = {
        "User-Agent": _BASE_UA,
        "Referer": "https://money.163.com/",
    }

    # 备用：网易历史 CSV 接口（另一个域名，支持区间查询）
    HIST_URL = "https://img1.money.126.net/data/{market}/time/day/{code}.js"

    @classmethod
    def get_daily_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        # 优先用历史日K接口
        klines = cls._fetch_hist(code, limit)
        if klines:
            return klines
        return []

    @classmethod
    def _fetch_hist(cls, code: str, limit: int) -> List[Kline]:
        """
        网易历史日K数据接口
        URL 示例: https://img1.money.126.net/data/hs/time/day/0600000.js
        市场: hs=沪深, hk=港股
        代码: 0XXXXXX=SH, 1XXXXXX=SZ
        """
        code_163 = code_to_163(code)
        if not code_163:
            return []

        market = "hs"
        url = cls.HIST_URL.format(market=market, code=code_163)

        try:
            resp = requests.get(url, headers=cls.HEADERS, timeout=15)
            resp.raise_for_status()
            text = resp.text.strip()

            # 返回格式: _ntes_quote_callback({"code":"0600000","candle":{...},...});
            # candle 是一个 dict，key 是日期，value 是 [open,high,low,close,volume,turnover]
            m = re.search(r'\((\{.*\})\)', text, re.DOTALL)
            if not m:
                return []

            import json
            obj = json.loads(m.group(1))
            candle = obj.get("candle") or {}

            klines = []
            for date_str in sorted(candle.keys()):
                row = candle[date_str]
                # row: [open, high, low, close, volume, turnover]
                if len(row) < 5:
                    continue
                klines.append(Kline(
                    date=date_str,
                    open=safe_float(row[0]),
                    high=safe_float(row[1]),
                    low=safe_float(row[2]),
                    close=safe_float(row[3]),
                    volume=safe_float(row[4]),
                    source="netease",
                ))

            # 只返回最近 limit 条
            return klines[-limit:] if len(klines) > limit else klines

        except Exception as e:
            print(f"NetEaseKline error: {e}")
        return []

    @classmethod
    def get_weekly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        return cls.get_daily_kline(code, limit=limit)

    @classmethod
    def get_monthly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        return cls.get_daily_kline(code, limit=limit)


# ==================== 新浪K线 ====================
class SinaKline:
    """
    新浪K线数据源
    修复3: 该接口返回的不是标准 JSON，而是 JSONP/自定义格式，需手动用 re 提取
    """

    BASE_URL = (
        "https://money.finance.sina.com.cn/quotes_service/api/json_v2.php"
        "/CN_MarketDataService.getKLineData"
    )

    HEADERS = {
        "User-Agent": _BASE_UA,
        "Referer": "https://finance.sina.com.cn/",
    }

    # scale 对照: 5=5分钟, 15=15分钟, 30=30分钟, 60=60分钟, 240=日K, 1200=周K, 2400=月K
    SCALE_MAP = {
        "1m": 1,
        "5m": 5,
        "15m": 15,
        "30m": 30,
        "60m": 60,
        "daily": 240,
        "weekly": 1200,
        "monthly": 2400,
    }

    @classmethod
    def _fetch(cls, code: str, scale: int, limit: int) -> List[Kline]:
        symbol = code_to_sina(code)
        if not symbol:
            return []

        params = {
            "symbol": symbol,
            "scale": scale,
            "ma": "no",
            "datalen": limit,
        }

        try:
            response = requests.get(cls.BASE_URL, params=params, headers=cls.HEADERS, timeout=15)
            response.encoding = "gb18030"
            text = response.text.strip()

            # 修复: 新浪接口有时返回 JS 变量赋值或 JSONP，用 re 提取 JSON 数组部分
            # 正常情况 text 本身就是 JSON 数组 [...], 但也可能是 "var x=[...];" 或空
            if not text or text in ('""', "''", "null", "undefined"):
                return []

            # 尝试从文本中提取 JSON 数组
            m = re.search(r'\[.*\]', text, re.DOTALL)
            if not m:
                return []

            import json
            data = json.loads(m.group(0))

            if not isinstance(data, list):
                return []

            klines = []
            for item in data:
                if not isinstance(item, dict):
                    continue
                klines.append(Kline(
                    date=item.get("day", ""),
                    open=safe_float(item.get("open", 0)),
                    close=safe_float(item.get("close", 0)),
                    high=safe_float(item.get("high", 0)),
                    low=safe_float(item.get("low", 0)),
                    volume=safe_float(item.get("volume", 0)),
                    source="sina",
                ))
            return klines

        except Exception as e:
            print(f"SinaKline error: {e}")
        return []

    @classmethod
    def get_daily_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        return cls._fetch(code, cls.SCALE_MAP["daily"], limit)

    @classmethod
    def get_weekly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        return cls._fetch(code, cls.SCALE_MAP["weekly"], limit)

    @classmethod
    def get_monthly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        return cls._fetch(code, cls.SCALE_MAP["monthly"], limit)

    @classmethod
    def get_minute_kline(cls, code: str, minute_type: str = "5m", limit: int = 100) -> List[Kline]:
        scale = cls.SCALE_MAP.get(minute_type, 5)
        return cls._fetch(code, scale, limit)


# ==================== 腾讯K线 ====================
class TencentKline:
    """
    腾讯K线数据源
    修复4: 原来用的 web.ifinance.ifeng.com 是凤凰财经（早已停用），
           改用腾讯自己的 K 线接口 web.ifzq.gtimg.cn
    """

    # 腾讯历史 K 线接口
    # period: day=日K, week=周K, month=月K
    BASE_URL = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"

    HEADERS = {
        "User-Agent": _BASE_UA,
        "Referer": "https://gu.qq.com/",
    }

    PERIOD_MAP = {
        "daily": "day",
        "weekly": "week",
        "monthly": "month",
    }

    @classmethod
    def _fetch(cls, code: str, period: str, limit: int) -> List[Kline]:
        symbol = code_to_sina(code)  # 腾讯用同新浪格式的代码
        if not symbol:
            return []

        params = {
            "_var": f"kline_{period}",
            "param": f"{symbol},{period},,{limit},qfq",
            "r": "0.1",
        }

        try:
            response = requests.get(cls.BASE_URL, params=params, headers=cls.HEADERS, timeout=15)
            response.encoding = "utf-8"
            text = response.text.strip()

            # 返回格式: kline_day={...};
            m = re.search(r'=(\{.*\});?$', text, re.DOTALL)
            if not m:
                return []

            import json
            obj = json.loads(m.group(1))

            # 结构: {"code":0,"data":{"sh600000":{"day":[...]}}}
            data_node = obj.get("data", {})
            stock_node = data_node.get(symbol, {})
            rows = stock_node.get(period, [])

            klines = []
            for row in rows:
                # row: ["2024-01-02", "open", "close", "high", "low", "volume", ...]
                if len(row) < 6:
                    continue
                klines.append(Kline(
                    date=str(row[0]),
                    open=safe_float(row[1]),
                    close=safe_float(row[2]),
                    high=safe_float(row[3]),
                    low=safe_float(row[4]),
                    volume=safe_float(row[5]),
                    source="tencent",
                ))
            return klines

        except Exception as e:
            print(f"TencentKline error: {e}")
        return []

    @classmethod
    def get_daily_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        return cls._fetch(code, "day", limit)

    @classmethod
    def get_weekly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        return cls._fetch(code, "week", limit)

    @classmethod
    def get_monthly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        return cls._fetch(code, "month", limit)


# ==================== 自动选择K线（支持多数据源兜底） ====================
class AutoKline:
    """自动选择K线数据源，按优先级尝试：东方财富 -> 网易 -> 新浪 -> 腾讯"""

    DAILY_PROVIDERS = [EastmoneyKline, NetEaseKline, SinaKline, TencentKline]

    @classmethod
    def get_daily_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        for provider in cls.DAILY_PROVIDERS:
            try:
                klines = provider.get_daily_kline(code, limit)
                if klines:
                    return klines
            except Exception:
                continue
        return []

    @classmethod
    def get_weekly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        for provider in cls.DAILY_PROVIDERS:
            try:
                klines = provider.get_weekly_kline(code, limit)
                if klines:
                    return klines
            except Exception:
                continue
        return []

    @classmethod
    def get_monthly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        for provider in cls.DAILY_PROVIDERS:
            try:
                klines = provider.get_monthly_kline(code, limit)
                if klines:
                    return klines
            except Exception:
                continue
        return []

    @classmethod
    def get_minute_kline(cls, code: str, minute_type: str = "5m", limit: int = 100) -> List[Kline]:
        # 只有东方财富支持分钟K线
        return EastmoneyKline.get_minute_kline(code, minute_type, limit)


# ==================== 快捷函数 ====================

def get_daily_kline(code: str, source: str = "auto", limit: int = 100) -> List[Kline]:
    """获取日K线数据

    Args:
        code: 股票代码，如 SH600000
        source: 数据源，"auto" | "eastmoney" | "netease" | "sina" | "tencent"
        limit: 返回条数
    """
    _map = {
        "eastmoney": EastmoneyKline.get_daily_kline,
        "netease":   NetEaseKline.get_daily_kline,
        "sina":      SinaKline.get_daily_kline,
        "tencent":   TencentKline.get_daily_kline,
    }
    fn = _map.get(source)
    if fn:
        return fn(code, limit)
    return AutoKline.get_daily_kline(code, limit)


def get_weekly_kline(code: str, source: str = "auto", limit: int = 100) -> List[Kline]:
    """获取周K线数据"""
    _map = {
        "eastmoney": EastmoneyKline.get_weekly_kline,
        "netease":   NetEaseKline.get_weekly_kline,
        "sina":      SinaKline.get_weekly_kline,
        "tencent":   TencentKline.get_weekly_kline,
    }
    fn = _map.get(source)
    if fn:
        return fn(code, limit)
    return AutoKline.get_weekly_kline(code, limit)


def get_monthly_kline(code: str, source: str = "auto", limit: int = 100) -> List[Kline]:
    """获取月K线数据"""
    _map = {
        "eastmoney": EastmoneyKline.get_monthly_kline,
        "netease":   NetEaseKline.get_monthly_kline,
        "sina":      SinaKline.get_monthly_kline,
        "tencent":   TencentKline.get_monthly_kline,
    }
    fn = _map.get(source)
    if fn:
        return fn(code, limit)
    return AutoKline.get_monthly_kline(code, limit)


def get_minute_kline(
    code: str,
    minute_type: str = "5m",
    source: str = "auto",
    limit: int = 100,
) -> List[Kline]:
    """获取分钟K线数据

    Args:
        code: 股票代码
        minute_type: "1m" | "5m" | "15m" | "30m" | "60m"
        source: 目前只有 eastmoney 支持分钟K线
        limit: 返回条数
    """
    if source == "sina":
        return SinaKline.get_minute_kline(code, minute_type, limit)
    # 东方财富是分钟K线的首选（也是目前唯一稳定支持的）
    return EastmoneyKline.get_minute_kline(code, minute_type, limit)
