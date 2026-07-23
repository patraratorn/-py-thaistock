"""CLI module for py-thaistock.

Expose a `thaistock` command-line tool for quick stock checks.
"""

from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> None:
    """Main entry point for the `thaistock` CLI.

    Usage::

        thaistock analyze PTT
        thaistock quote PTT SCC KBANK
        thaistock market
        thaistock compare PTT SCC KBANK
        thaistock validate PTT
        thaistock top gainers
        thaistock calendar
    """
    parser = argparse.ArgumentParser(
        prog="thaistock",
        description="Thai stock market data at your fingertips.",
    )
    sub = parser.add_subparsers(dest="command", help="Available commands")

    # quote
    quote_p = sub.add_parser("quote", help="Get stock quotes")
    quote_p.add_argument("symbols", nargs="+", help="Stock symbols")
    quote_p.add_argument("--raw", action="store_true", help="Raw output")

    # analyze
    analyze_p = sub.add_parser("analyze", help="Full stock analysis")
    analyze_p.add_argument("symbol", help="Stock symbol")

    # market
    sub.add_parser("market", help="Market overview (SET index)")

    # compare
    compare_p = sub.add_parser("compare", help="Compare stocks")
    compare_p.add_argument("symbols", nargs="+", help="Stock symbols")

    # validate
    validate_p = sub.add_parser("validate", help="Cross-source validation")
    validate_p.add_argument("symbol", help="Stock symbol")

    # top
    top_p = sub.add_parser("top", help="Top movers")
    top_p.add_argument("type", choices=["gainers", "losers", "volume"],
                       help="Type of screening")

    # calendar
    sub.add_parser("calendar", help="Check if market is open")

    # version
    sub.add_parser("version", help="Show version")

    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return

    # Dispatch
    from py_thaistock import ThaistockClient

    client = ThaistockClient(timeout=30)

    try:
        if args.command == "quote":
            _cmd_quote(client, args.symbols, args.raw)
        elif args.command == "analyze":
            _cmd_analyze(client, args.symbol)
        elif args.command == "market":
            _cmd_market(client)
        elif args.command == "compare":
            _cmd_compare(client, args.symbols)
        elif args.command == "validate":
            _cmd_validate(client, args.symbol)
        elif args.command == "top":
            _cmd_top(client, args.type)
        elif args.command == "calendar":
            _cmd_calendar(client)
        elif args.command == "version":
            _cmd_version()
    finally:
        client.close()


def _cmd_quote(client, symbols, raw):
    if raw:
        for s in symbols:
            try:
                q = client.price.quote(s, raw=True)
                print(f"{s}: {q}")
            except Exception as e:
                print(f"{s}: {e}")
    else:
        from py_thaistock.price.quote import get_quotes
        df = get_quotes(client._session, symbols)
        print(df.to_string())


def _cmd_analyze(client, symbol):
    r = client.analyze(symbol)
    print(r.display)


def _cmd_market(client):
    from py_thaistock.thai import ThaiClient
    tc = ThaiClient()
    try:
        print(tc.ตลาด.สรุปตลาด())
        idx = client.market.indices()
        print()
        print(idx.to_string())
    finally:
        tc.close()


def _cmd_compare(client, symbols):
    print(client.compare(*symbols))


def _cmd_validate(client, symbol):
    r = client.validate.verify_price(symbol)
    print(f"Symbol: {r.symbol}")
    print(f"Price: {r.value}")
    print(f"Trust: {r.trust_level} (from {r.sources_checked} sources)")
    print(f"Sources: {r.source_values}")
    print(f"Note: {r.note}")


def _cmd_top(client, stype):
    if stype == "gainers":
        df = client.screener.top_gainers(10)
    elif stype == "losers":
        df = client.screener.top_losers(10)
    else:
        df = client.screener.top_volume(10)
    print(df.to_string())


def _cmd_calendar(client):
    cal = client.calendar
    status = "OPEN" if cal.is_market_open() else "CLOSED"
    print(f"Market Status: {status}")
    print(f"Smart Cache TTL: {cal.smart_cache_ttl()}s")
    print(f"Next Open: {cal.next_open()}")


def _cmd_version():
    from py_thaistock._version import __version__
    print(f"py-thaistock v{__version__}")


if __name__ == "__main__":
    main()
