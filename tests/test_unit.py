"""单元测试：不依赖网络，覆盖代码转换、K 线解析、源助手等纯逻辑。"""

from stock_api.index import get_sources, get_provider_capabilities
from stock_api.stocks.kline import (
    code_to_secid,
    code_to_sina,
    parse_kline_item,
    Kline,
    get_klines,
)
from stock_api.stocks.shared import normalize_codes


def test_get_sources():
    assert get_sources() == ["tencent", "sina", "eastmoney"]


def test_provider_capabilities_shape():
    caps = get_provider_capabilities()
    for name in get_sources():
        assert name in caps
        assert "get_stock" in caps[name]
        assert "get_klines" in caps[name]


def test_code_to_secid():
    assert code_to_secid("SH600519") == "1.600519"
    assert code_to_secid("SZ000651") == "0.000651"
    assert code_to_secid("HK00700") == "116.00700"
    assert code_to_secid("USAAPL") == "105.AAPL"


def test_code_to_sina():
    assert code_to_sina("SH600519") == "sh600519"
    assert code_to_sina("SZ000651") == "sz000651"
    assert code_to_sina("HK00700") == "hk00700"
    assert code_to_sina("USAAPL") == "usaapl"


def test_parse_kline_item():
    k = parse_kline_item("2024-01-02,100.0,101.0,102.0,99.0,10000")
    assert isinstance(k, Kline)
    assert k.date == "2024-01-02"
    assert k.open == 100.0
    assert k.close == 101.0
    assert k.high == 102.0
    assert k.low == 99.0
    assert k.volume == 10000.0


def test_parse_kline_item_invalid():
    assert parse_kline_item("too,few") is None


def test_kline_to_dict():
    k = Kline(date="2024-01-02", open=1, close=2, high=3, low=0, volume=10, source="tencent")
    d = k.to_dict()
    assert d["date"] == "2024-01-02"
    assert d["source"] == "tencent"
    assert set(d.keys()) == {"date", "open", "close", "high", "low", "volume", "source"}


def test_get_klines_offline_sina_returns_list():
    # 新浪 K 线已下线，应返回空列表而非抛错
    result = get_klines("SH600519", source="sina")
    assert isinstance(result, list)
    assert result == []


def test_normalize_codes_dedup():
    assert normalize_codes(["SH600519", "SH600519", ""]) == ["SH600519"]
