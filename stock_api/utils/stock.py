from dataclasses import dataclass, field
from typing import Optional, Any
from stock_api.utils.constants import DEFAULT_STRING, DEFAULT_NUMBER

@dataclass
class Stock:
    code: str = DEFAULT_STRING
    name: str = DEFAULT_STRING
    percent: float = DEFAULT_NUMBER
    now: float = DEFAULT_NUMBER
    low: float = DEFAULT_NUMBER
    high: float = DEFAULT_NUMBER
    yesterday: float = DEFAULT_NUMBER
    open: float = DEFAULT_NUMBER
    volume: float = DEFAULT_NUMBER
    amount: float = DEFAULT_NUMBER
    amplitude: float = DEFAULT_NUMBER
    turnover: float = DEFAULT_NUMBER
    pe: float = DEFAULT_NUMBER
    pb: float = DEFAULT_NUMBER
    total_market_cap: float = DEFAULT_NUMBER
    circulating_market_cap: float = DEFAULT_NUMBER
    raw: Any = None
    source: Optional[str] = None

    def to_dict(self):
        return {
            "code": self.code,
            "name": self.name,
            "percent": self.percent,
            "now": self.now,
            "low": self.low,
            "high": self.high,
            "yesterday": self.yesterday,
            "open": self.open,
            "volume": self.volume,
            "amount": self.amount,
            "amplitude": self.amplitude,
            "turnover": self.turnover,
            "pe": self.pe,
            "pb": self.pb,
            "total_market_cap": self.total_market_cap,
            "circulating_market_cap": self.circulating_market_cap,
            "raw": self.raw,
            "source": self.source,
        }
