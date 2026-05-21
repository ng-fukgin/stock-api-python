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

def print_json(value):
    print(json.dumps(value, indent=2, ensure_ascii=False))

def main():
    parser = argparse.ArgumentParser(description="Stock API CLI", add_help=False)
    parser.add_argument("command", choices=["get-stock", "get-stocks", "search", "inspect-stock", "help"], nargs="?")
    parser.add_argument("values", nargs="*")
    parser.add_argument("--source", "-s", choices=SOURCES.keys(), default="auto")

    args = parser.parse_args()

    if not args.command or args.command == "help":
        parser.print_help()
        print("\nExamples:")
        print("  stock-api get-stock SH510500")
        print("  stock-api get-stocks SH510500 SZ000651")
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
            
        elif args.command == "search":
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
