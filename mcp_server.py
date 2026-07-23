#!/usr/bin/env python3
"""MCP (Model Context Protocol) Server for py-thaistock.

Exposes Thai stock market data as tools that AI agents (Claude, Cursor,
Copilot) can call directly.

Usage:
    python mcp_server.py
    # Or via Claude Code MCP config:
    # {
    #   "mcpServers": {
    #     "thaistock": {
    #       "command": "python",
    #       "args": ["path/to/mcp_server.py"]
    #     }
    #   }
    # }
"""

from __future__ import annotations

import json
import sys
from typing import Any

# MCP protocol constants
JSONRPC = "2.0"
METHOD_INITIALIZE = "initialize"
METHOD_TOOLS_LIST = "tools/list"
METHOD_TOOLS_CALL = "tools/call"
METHOD_NOTIFICATION = "notifications/initialized"


def handle_request(request: dict) -> dict | None:
    """Handle a single MCP JSON-RPC request. Returns None for notifications."""
    method = request.get("method", "")
    req_id = request.get("id")

    if method == METHOD_INITIALIZE:
        return _response(req_id, {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {
                "name": "py-thaistock",
                "version": "0.5.0",
            },
        })

    if method == METHOD_NOTIFICATION:
        return None  # No response for notifications

    if method == METHOD_TOOLS_LIST:
        return _response(req_id, {"tools": _get_tools()})

    if method == METHOD_TOOLS_CALL:
        params = request.get("params", {})
        tool_name = params.get("name", "")
        arguments = params.get("arguments", {})
        result = _call_tool(tool_name, arguments)
        return _response(req_id, {"content": [{"type": "text", "text": result}]})

    return _error(req_id, -32601, f"Method not found: {method}")


def _get_tools() -> list[dict]:
    """Return the list of available MCP tools."""
    return [
        {
            "name": "get_stock_quote",
            "description": "Get real-time (delayed) Thai stock price. Returns price, change%, volume, day range, 52-week range. Use .BK suffix for Yahoo Finance (e.g., PTT.BK).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "symbol": {"type": "string", "description": "Stock symbol, e.g., PTT, SCC, KBANK, AOT, CPALL"}
                },
                "required": ["symbol"],
            },
        },
        {
            "name": "get_stock_history",
            "description": "Get historical OHLCV data for a Thai stock. Returns date, open, high, low, close, volume.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "symbol": {"type": "string", "description": "Stock symbol"},
                    "start": {"type": "string", "description": "Start date YYYY-MM-DD (optional, default 1 year ago)"},
                    "end": {"type": "string", "description": "End date YYYY-MM-DD (optional, default today)"},
                },
                "required": ["symbol"],
            },
        },
        {
            "name": "get_set_index",
            "description": "Get the current SET Index value, change, and daily range. Also works for SET50, SET100, mai, sSET.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Index name: SET, SET50, SET100, mai, or sSET (default: SET)"},
                },
            },
        },
        {
            "name": "list_thai_stocks",
            "description": "List all securities on the Thai stock market (2,253+ stocks). Includes symbol, name, market, sector.",
            "inputSchema": {
                "type": "object",
                "properties": {},
            },
        },
        {
            "name": "screen_top_movers",
            "description": "Find top gaining, losing, or highest volume Thai stocks.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "type": {"type": "string", "enum": ["gainers", "losers", "volume"], "description": "Type of screening (default: gainers)"},
                    "n": {"type": "integer", "description": "Number of results (default: 10)"},
                },
            },
        },
        {
            "name": "analyze_stock",
            "description": "Full stock analysis with BUY/SELL/HOLD recommendation. Combines technical (RSI, MACD, MA, Bollinger) and fundamental analysis. Returns a score 0-100 and specific price targets.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "symbol": {"type": "string", "description": "Stock symbol to analyze"},
                },
                "required": ["symbol"],
            },
        },
        {
            "name": "compare_stocks",
            "description": "Compare multiple Thai stocks side-by-side. Shows price, change%, volume, and identifies best/worst performer.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "symbols": {"type": "array", "items": {"type": "string"}, "description": "List of stock symbols to compare"},
                },
                "required": ["symbols"],
            },
        },
        {
            "name": "is_market_open",
            "description": "Check if the Stock Exchange of Thailand is currently open for trading. Also returns next market open time.",
            "inputSchema": {
                "type": "object",
                "properties": {},
            },
        },
        {
            "name": "get_dividend_history",
            "description": "Get dividend payment history for a Thai stock. Returns payment dates, amounts, and annual yield.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "symbol": {"type": "string", "description": "Stock symbol"},
                },
                "required": ["symbol"],
            },
        },
        {
            "name": "get_market_summary",
            "description": "Get a Thai-language summary of the current market situation including SET index, top movers, and market status.",
            "inputSchema": {
                "type": "object",
                "properties": {},
            },
        },
    ]


def _call_tool(name: str, args: dict) -> str:
    """Execute a tool and return the result as a string."""
    try:
        from py_thaistock import ThaistockClient

        client = ThaistockClient(timeout=30)

        try:
            if name == "get_stock_quote":
                symbol = args.get("symbol", "PTT")
                df = client.price.quote(symbol)
                return df.to_string()

            elif name == "get_stock_history":
                symbol = args.get("symbol", "PTT")
                start = args.get("start")
                end = args.get("end")
                df = client.price.history(symbol, start=start, end=end)
                return f"({len(df)} rows)\n" + df.tail(20).to_string()

            elif name == "get_set_index":
                idx_name = args.get("name", "SET")
                df = client.market.index(idx_name)
                return df.to_string()

            elif name == "list_thai_stocks":
                df = client.market.listings()
                return f"({len(df)} securities)\n" + df.head(50).to_string()

            elif name == "screen_top_movers":
                stype = args.get("type", "gainers")
                n = args.get("n", 10)
                if stype == "gainers":
                    df = client.screener.top_gainers(n)
                elif stype == "losers":
                    df = client.screener.top_losers(n)
                else:
                    df = client.screener.top_volume(n)
                return df.to_string()

            elif name == "analyze_stock":
                symbol = args.get("symbol", "PTT")
                r = client.analyze(symbol)
                return r.display

            elif name == "compare_stocks":
                symbols = args.get("symbols", ["PTT", "SCC"])
                return client.compare(*symbols)

            elif name == "is_market_open":
                cal = client.calendar
                status = "OPEN" if cal.is_market_open() else "CLOSED"
                return f"Market: {status}\nNext open: {cal.next_open()}\nCache TTL: {cal.smart_cache_ttl()}s"

            elif name == "get_dividend_history":
                symbol = args.get("symbol", "PTT")
                df = client.dividend.history(symbol)
                return df.to_string()

            elif name == "get_market_summary":
                from py_thaistock.thai import ThaiClient
                tc = ThaiClient()
                try:
                    market = tc.ตลาด.สรุปตลาด()
                    gainers = client.screener.top_gainers(5)
                    return f"{market}\n\nTop 5 Gainers:\n{gainers.to_string()}"
                finally:
                    tc.close()

            else:
                return f"Unknown tool: {name}"

        finally:
            client.close()

    except Exception as e:
        return f"Error: {e}"


def _response(req_id: Any, result: dict) -> dict:
    return {"jsonrpc": JSONRPC, "id": req_id, "result": result}


def _error(req_id: Any, code: int, message: str) -> dict:
    return {"jsonrpc": JSONRPC, "id": req_id, "error": {"code": code, "message": message}}


# ── STDIO Transport ──────────────────────────────────────

def main() -> None:
    """Run the MCP server over stdio (reads JSON-RPC from stdin)."""
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
            response = handle_request(request)
            if response is not None:
                sys.stdout.write(json.dumps(response) + "\n")
                sys.stdout.flush()
        except json.JSONDecodeError:
            continue
        except Exception as e:
            err = _error(None, -32603, str(e))
            sys.stdout.write(json.dumps(err) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
