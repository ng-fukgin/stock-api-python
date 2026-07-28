from dataclasses import dataclass
from typing import List, Optional
import re
import json
import time
import random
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


def code_to_sina(code: str) -> str:
    """将股票代码转换为新浪/腾讯格式（sh/sz/hk/us 前缀）"""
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

# 全局 Session，复用 TCP 连接，避免每次请求重新握手被风控断开
_eastmoney_session: Optional[requests.Session] = None


def _get_eastmoney_session() -> requests.Session:
    """获取（或新建）东方财富专用 Session"""
    global _eastmoney_session
    if _eastmoney_session is None:
        s = requests.Session()
        s.headers.update({
            "User-Agent": _BASE_UA,
            "Referer": "https://quote.eastmoney.com/",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
        })
        _eastmoney_session = s
    return _eastmoney_session


class EastmoneyKline:
    """
    东方财富K线数据源

    历史K线（日/周/月）对连续请求有频率限制：
    - 使用全局 Session 复用 TCP 连接
    - 每次请求前加随机延迟（1~3 秒）
    - 分钟K线限制较宽松，无需延迟
    """

    BASE_URL = "https://push2his.eastmoney.com/api/qt/stock/kline/get"

    # klt >= 101 为日/周/月，需要加延迟；< 100 为分钟级，不限制
    _THROTTLE_THRESHOLD = 100

    # 复权方式 -> 东方财富 fqt 参数（0 不复权 / 1 前复权 / 2 后复权）
    ADJUST_FQT = {"none": 0, "qfq": 1, "hfq": 2}

    @classmethod
    def get_kline(
        cls,
        code: str,
        klt: int = KLINE_PERIOD_DAILY,
        limit: int = 100,
        throttle: bool = True,
        adjust: str = "qfq",
    ) -> List[Kline]:
        secid = code_to_secid(code)
        if not secid:
            return []

        # 日/周/月历史K线加随机延迟，降低被风控概率
        if throttle and klt >= cls._THROTTLE_THRESHOLD:
            time.sleep(random.uniform(1.0, 3.0))

        fqt = cls.ADJUST_FQT.get(adjust, 1)
        params = {
            "secid": secid,
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
            "klt": klt,
            "fqt": fqt,
            "end": "20500101",
            "lmt": limit,
        }

        try:
            session = _get_eastmoney_session()
            response = session.get(cls.BASE_URL, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            klines_data = (data.get("data") or {}).get("klines") or []
            klines = parse_kline_data(klines_data)
            for k in klines:
                k.source = "eastmoney"
            return klines
        except Exception as e:
            print(f"EastmoneyKline error: {e}")
            # Session 可能已失效，下次重建
            global _eastmoney_session
            _eastmoney_session = None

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
        # 分钟K线不加延迟
        return cls.get_kline(code, klt, limit, throttle=False)

    @classmethod
    def get_kline_period(cls, code: str, period: str = "day", limit: int = 120, adjust: str = "qfq") -> List[Kline]:
        """按统一周期名获取 K 线（供 get_klines 统一入口调用）。

        period 支持 day/week/month/1m/5m/15m/30m/60m。
        """
        klt = KLINE_PERIOD_MAP.get(period)
        if klt is None:
            return []
        # throttle 由 get_kline 内部按 klt 自动判断（日/周/月加延迟，分钟不加）
        return cls.get_kline(code, klt, limit, throttle=True, adjust=adjust)


# ==================== 腾讯K线 ====================
class TencentKline:
    """
    腾讯K线数据源（web.ifzq.gtimg.cn）

    param 格式：{symbol},{period},,,{limit},qfq
    - start/end 字段留空（两个连续逗号占位）
    - 末尾加 qfq 表示前复权
    - 返回数据的 key 为 qfq{period}（如 qfqday、qfqweek、qfqmonth）
    - 接口出错时 data 为普通 dict 但不含股票节点，需做存在性判断
    """

    BASE_URL = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"

    HEADERS = {
        "User-Agent": _BASE_UA,
        "Referer": "https://gu.qq.com/",
    }

    # period 值 -> (param 中的周期名, data 中的 key 名)
    PERIOD_MAP = {
        "day":   ("day",   "qfqday"),
        "week":  ("week",  "qfqweek"),
        "month": ("month", "qfqmonth"),
    }

    # 复权方式 -> 腾讯 K 线后缀（空字符串表示不复权）
    ADJUST_SUFFIX = {"none": "", "qfq": "qfq", "hfq": "hfq"}

    @classmethod
    def _fetch(cls, code: str, period: str, limit: int, adjust: str = "qfq") -> List[Kline]:
        """获取单个周期的 K 线。

        Args:
            code: 股票代码，如 SH600519
            period: "day" | "week" | "month"
            limit: 返回条数
            adjust: "none"（不复权）| "qfq"（前复权）| "hfq"（后复权）
        """
        symbol = code_to_sina(code)
        if not symbol or period not in cls.PERIOD_MAP:
            return []

        period_param, _ = cls.PERIOD_MAP[period]
        suffix = cls.ADJUST_SUFFIX.get(adjust, "qfq")
        # 不复权时腾讯返回 key 不带前缀（day/week/month），复权时带 qfq/hfq 前缀
        data_key = f"{suffix}{period_param}" if suffix else period_param

        # param 格式：symbol,period,start,end,limit,fq
        # start/end 留空，用连续逗号占位；fq 为空表示不复权
        params = {
            "_var": f"kline_{period_param}",
            "param": f"{symbol},{period_param},,,{limit},{suffix}",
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

            obj = json.loads(m.group(1))

            # data 节点在接口报错时仍为 dict，但不含股票子节点
            data_node = obj.get("data")
            if not isinstance(data_node, dict):
                return []

            stock_node = data_node.get(symbol)
            if not isinstance(stock_node, dict):
                return []

            rows = stock_node.get(data_key, [])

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
    def get_kline_period(cls, code: str, period: str = "day", limit: int = 120, adjust: str = "qfq") -> List[Kline]:
        """按统一周期名获取 K 线（供 get_klines 统一入口调用）。"""
        if period in cls.PERIOD_MAP:
            return cls._fetch(code, period, limit, adjust)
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


# ==================== 已下线数据源（保留类以兼容旧调用） ====================
class NetEaseKline:
    """
    网易财经K线数据源

    img1.money.126.net 域名已无法解析，接口不可用。
    保留此类以兼容旧调用，所有方法均返回空列表。
    """

    @classmethod
    def get_daily_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        print("NetEaseKline: 接口已下线，跳过")
        return []

    @classmethod
    def get_weekly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        return []

    @classmethod
    def get_monthly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        return []


class SinaKline:
    """
    新浪K线数据源

    CN_MarketDataService.getKLineData 接口已返回 Service not valid，不可用。
    保留此类以兼容旧调用，所有方法均返回空列表。
    """

    @classmethod
    def get_daily_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        print("SinaKline: 接口已下线，跳过")
        return []

    @classmethod
    def get_weekly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        return []

    @classmethod
    def get_monthly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        return []

    @classmethod
    def get_minute_kline(cls, code: str, minute_type: str = "5m", limit: int = 100) -> List[Kline]:
        return []


# ==================== 自动选择K线（支持多数据源兜底） ====================
class AutoKline:
    """
    自动选择K线数据源，按优先级依次尝试：腾讯 -> 东方财富
    - 腾讯：无频率限制，优先使用
    - 东方财富：历史K线有频率限制，作为兜底；分钟K线稳定，直接使用
    """

    # 日/周/月 K线可用数据源（按优先级排列）
    PROVIDERS = [TencentKline, EastmoneyKline]

    @classmethod
    def get_daily_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        for provider in cls.PROVIDERS:
            try:
                klines = provider.get_daily_kline(code, limit)
                if klines:
                    return klines
            except Exception:
                continue
        return []

    @classmethod
    def get_weekly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        for provider in cls.PROVIDERS:
            try:
                klines = provider.get_weekly_kline(code, limit)
                if klines:
                    return klines
            except Exception:
                continue
        return []

    @classmethod
    def get_monthly_kline(cls, code: str, limit: int = 100) -> List[Kline]:
        for provider in cls.PROVIDERS:
            try:
                klines = provider.get_monthly_kline(code, limit)
                if klines:
                    return klines
            except Exception:
                continue
        return []

    @classmethod
    def get_minute_kline(cls, code: str, minute_type: str = "5m", limit: int = 100) -> List[Kline]:
        # 东方财富是目前唯一支持分钟K线的数据源
        return EastmoneyKline.get_minute_kline(code, minute_type, limit)


# ==================== 快捷函数 ====================

def get_daily_kline(code: str, source: str = "auto", limit: int = 100) -> List[Kline]:
    """获取日K线数据

    Args:
        code: 股票代码，如 SH600000
        source: 数据源，"auto" | "eastmoney" | "tencent"
        limit: 返回条数
    """
    _map = {
        "eastmoney": EastmoneyKline.get_daily_kline,
        "tencent":   TencentKline.get_daily_kline,
        # 兼容旧调用，实际已下线
        "netease":   NetEaseKline.get_daily_kline,
        "sina":      SinaKline.get_daily_kline,
    }
    fn = _map.get(source)
    if fn:
        return fn(code, limit)
    return AutoKline.get_daily_kline(code, limit)


def get_weekly_kline(code: str, source: str = "auto", limit: int = 100) -> List[Kline]:
    """获取周K线数据

    Args:
        code: 股票代码，如 SH600000
        source: 数据源，"auto" | "eastmoney" | "tencent"
        limit: 返回条数
    """
    _map = {
        "eastmoney": EastmoneyKline.get_weekly_kline,
        "tencent":   TencentKline.get_weekly_kline,
        "netease":   NetEaseKline.get_weekly_kline,
        "sina":      SinaKline.get_weekly_kline,
    }
    fn = _map.get(source)
    if fn:
        return fn(code, limit)
    return AutoKline.get_weekly_kline(code, limit)


def get_monthly_kline(code: str, source: str = "auto", limit: int = 100) -> List[Kline]:
    """获取月K线数据

    Args:
        code: 股票代码，如 SH600000
        source: 数据源，"auto" | "eastmoney" | "tencent"
        limit: 返回条数
    """
    _map = {
        "eastmoney": EastmoneyKline.get_monthly_kline,
        "tencent":   TencentKline.get_monthly_kline,
        "netease":   NetEaseKline.get_monthly_kline,
        "sina":      SinaKline.get_monthly_kline,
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
        code: 股票代码，如 SH600000
        minute_type: "1m" | "5m" | "15m" | "30m" | "60m"
        source: 数据源，目前只有 eastmoney 支持分钟K线
        limit: 返回条数；东方财富返回的是截止当前最近 N 根 bar，无固定起始日期
    """
    return EastmoneyKline.get_minute_kline(code, minute_type, limit)


# ==================== 统一 K 线入口（对齐原版 getKlines 形态） ====================

# 分钟级周期集合（仅东方财富支持）
_MINUTE_PERIODS = {"1m", "5m", "15m", "30m", "60m"}


def get_klines(
    code: str,
    period: str = "day",
    adjust: str = "none",
    count: int = 120,
    source: str = "auto",
) -> List[Kline]:
    """统一获取 K 线数据，对齐原版 stock-api 的 getKlines 调用形态。

    Args:
        code: 股票代码，如 SH600519
        period: "day" | "week" | "month" | "1m" | "5m" | "15m" | "30m" | "60m"
        adjust: "none"（不复权）| "qfq"（前复权）| "hfq"（后复权）
        count: 返回条数，默认 120
        source: "auto" | "tencent" | "sina" | "eastmoney"

    Returns:
        Kline 列表（按时间升序），失败时返回空列表。

    Notes:
        - 新浪 K 线接口已下线，source="sina" 时返回空列表
        - 分钟 K 线仅东方财富支持，其它源会回落到东方财富
        - 腾讯 K 线支持前/后复权；不复权时取腾讯原始日线
    """
    src = (source or "auto").lower()
    period = period.lower()

    # 分钟 K 线只走东方财富
    if period in _MINUTE_PERIODS:
        return EastmoneyKline.get_minute_kline(code, period, count)

    if src == "tencent":
        return TencentKline.get_kline_period(code, period, count, adjust)
    if src == "eastmoney":
        return EastmoneyKline.get_kline_period(code, period, count, adjust)
    if src == "sina":
        # 新浪 K 线已下线，返回空
        return []

    # auto: 腾讯 -> 东方财富 依次兜底
    for provider in (TencentKline, EastmoneyKline):
        try:
            ks = provider.get_kline_period(code, period, count, adjust)
            if ks:
                return ks
        except Exception:
            continue
    return []
