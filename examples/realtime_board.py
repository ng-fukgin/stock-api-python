"""实时行情看板：拉取多只股票的实时数据，输出格式化表格。

用法：
    python examples/realtime_board.py                          # 默认自选股列表
    python examples/realtime_board.py SH600519 SZ300750 HK00700  # 自定义代码
"""

import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from stock_api.index import Auto


DEFAULT_CODES = ["SH600519", "SZ000651", "SH600036", "SZ300750", "HK00700", "USAAPL"]


def print_board(codes):
    stocks = Auto.get_stocks(codes)

    # 表头
    header = f"{'代码':<12} {'名称':<10} {'现价':>10} {'涨跌幅':>8} {'最高':>10} {'最低':>10} {'来源':<8}"
    print("=" * len(header))
    print(header)
    print("-" * len(header))

    for s in stocks:
        pct = f"{s.percent:+.2%}" if s.now else "---"
        now = f"{s.now:.2f}" if s.now else "---"
        high = f"{s.high:.2f}" if s.high else "---"
        low = f"{s.low:.2f}" if s.low else "---"
        print(f"{s.code:<12} {s.name:<10} {now:>10} {pct:>8} {high:>10} {low:>10} {(s.source or ''):<8}")

    print("=" * len(header))


if __name__ == "__main__":
    codes = sys.argv[1:] if len(sys.argv) > 1 else DEFAULT_CODES
    print_board(codes)
