from dataclasses import dataclass, field
from typing import Optional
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
            "source": self.source,
        }
