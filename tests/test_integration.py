"""集成测试：需要可访问行情接口的网络，失败时自动跳过（不因网络问题导致 CI 红）。"""

import pytest

from stock_api.index import Auto, Tencent
from stock_api.stocks.kline import get_klines


def _network_available() -> bool:
    try:
        stock = Tencent.get_stock("SH600519")
        return bool(stock.name) and stock.name != "---"
    except Exception:
        return False


LIVE = _network_available()


@pytest.mark.skipif(not LIVE, reason="需要可访问行情接口的网络")
def test_live_get_stock():
    stock = Auto.get_stock("SH600519")
    assert stock.name
    assert stock.now > 0
    assert stock.source in {"tencent", "sina", "eastmoney"}


@pytest.mark.skipif(not LIVE, reason="需要可访问行情接口的网络")
def test_live_get_klines_day():
    klines = get_klines("SH600519", period="day", count=10)
    assert len(klines) > 0
    assert all(k.close for k in klines)
    # 按时间升序
    dates = [k.date for k in klines]
    assert dates == sorted(dates)
