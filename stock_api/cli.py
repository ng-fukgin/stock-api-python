import sys
import json
import argparse
from stock_api.index import Tencent, Sina, Eastmoney, Auto

SOURCES = {
    "tencent": Tencent,
    "sina": Sina,
    "eastmoney": Eastmoney,
    "auto": Auto
}

# 命令别名：保持与原版 CLI 命名一致（search-stocks）
_COMMAND_ALIASES = {
    "search-stocks": "search",
}


def print_json(value):
    print(json.dumps(value, indent=2, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description="Stock API CLI", add_help=True)
    parser.add_argument(
        "command",
        choices=["get-stock", "get-stocks", "get-klines", "search", "search-stocks", "inspect-stock", "help"],
        nargs="?",
    )
    parser.add_argument("values", nargs="*")
    parser.add_argument("--source", "-s", choices=SOURCES.keys(), default="auto")
    parser.add_argument("--period", "-p", default="day", help="day | week | month | 1m | 5m | 15m | 30m | 60m")
    parser.add_argument("--adjust", "-a", default="none", help="none | qfq | hfq")
    parser.add_argument("--count", "-n", type=int, default=120, help="返回条数")

    args = parser.parse_args()
    command = _COMMAND_ALIASES.get(args.command, args.command)

    if not args.command or args.command == "help":
        parser.print_help()
        print("\nExamples:")
        print("  stock-api get-stock SH510500")
        print("  stock-api get-stocks SH510500 SZ000651")
        print("  stock-api get-klines SH600519 --period day --count 120")
        print("  stock-api search 格力电器 --source eastmoney")
        return

    source = SOURCES[args.source]

    try:
        if args.command == "get-stock":
            if not args.values:
                print("Usage: stock-api get-stock <code>")
                sys.exit(1)
            stock = source.get_stock(args.values[0])
            print_json(stock.to_dict() if hasattr(stock, 'to_dict') else stock)

        elif args.command == "get-stocks":
            if not args.values:
                print("Usage: stock-api get-stocks <code...>")
                sys.exit(1)
            stocks = source.get_stocks(args.values)
            print_json([s.to_dict() if hasattr(s, 'to_dict') else s for s in stocks])

        elif command == "get-klines":
            if not args.values:
                print("Usage: stock-api get-klines <code> [--period day] [--count 120] [--adjust none]")
                sys.exit(1)
            klines = source.get_klines(args.values[0], period=args.period, adjust=args.adjust, count=args.count)
            print_json([k.to_dict() if hasattr(k, 'to_dict') else k for k in klines])

        elif command == "search":
            if not args.values:
                print("Usage: stock-api search <keyword>")
                sys.exit(1)
            stocks = source.search_stocks(" ".join(args.values))
            print_json([s.to_dict() if hasattr(s, 'to_dict') else s for s in stocks])

        elif args.command == "inspect-stock":
            if not args.values:
                print("Usage: stock-api inspect-stock <code>")
                sys.exit(1)
            result = source.inspect_stock(args.values[0])
            print_json(result)

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
