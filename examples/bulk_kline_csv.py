"""批量下载多只股票的日K线数据，保存为 CSV 文件。

用法：
    python examples/bulk_kline_csv.py                                    # 默认下载到 output/
    python examples/bulk_kline_csv.py SH600519 SZ300750 -o my_data.csv   # 指定输出文件
"""

import os, sys, csv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from stock_api.stocks.kline import TencentKline


DEFAULT_CODES = ["SH600519", "SZ000651", "SH600036", "SZ300750"]
LIMIT = 250


def download(codes, out_dir="output", limit=LIMIT):
    os.makedirs(out_dir, exist_ok=True)

    for code in codes:
        klines = TencentKline.get_daily_kline(code, limit=limit)
        if not klines:
            print(f"[WARN] {code}: 无数据，跳过")
            continue

        path = os.path.join(out_dir, f"{code}_daily.csv")
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["date", "open", "close", "high", "low", "volume", "source"])
            for k in klines:
                writer.writerow([k.date, k.open, k.close, k.high, k.low, k.volume, k.source])
        print(f"[OK] {code}: {len(klines)} bars → {path}")

    print(f"\n完成！共下载 {len(codes)} 只股票，保存在 {out_dir}/")


if __name__ == "__main__":
    args = sys.argv[1:]
    codes = []
    out_path = None

    i = 0
    while i < len(args):
        if args[i] in ("-o", "--output"):
            i += 1
            out_path = args[i]
        elif args[i].startswith("-"):
            pass  # ignore unknown flags
        else:
            codes.append(args[i])
        i += 1

    codes = codes or DEFAULT_CODES
    if out_path:
        # 单文件模式：所有股票写入同一 CSV（带 code 列）
        import csv as _csv
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
            w = _csv.writer(f)
            w.writerow(["code", "date", "open", "close", "high", "low", "volume", "source"])
            for code in codes:
                ks = TencentKline.get_daily_kline(code, limit=LIMIT)
                for k in ks:
                    w.writerow([code, k.date, k.open, k.close, k.high, k.low, k.volume, k.source])
        print(f"[OK] {len(codes)} stocks → {out_path}")
    else:
        download(codes)
