"""
LINE Bot Blueprint for py-thaistock
===================================
A ready-to-deploy LINE Messaging API bot that wraps py-thaistock.

Setup:
1. pip install py-thaistock line-bot-sdk flask
2. Set LINE_CHANNEL_SECRET and LINE_CHANNEL_ACCESS_TOKEN env vars
3. Run: python line_bot.py
4. Register webhook URL with LINE Developer Console

Usage in LINE chat:
  "PTT" or "PTT ราคา" → PTT quote + quick analysis
  "SET" or "ตลาด" → Market overview
  "หุ้นขึ้น" → Top gainers
  "หุ้นลง" → Top losers
  "วิเคราะห์ PTT" → Full analysis
  "เทียบ PTT SCC KBANK" → Compare stocks
"""

from __future__ import annotations

import os
from typing import Any

from flask import Flask, request, abort

app = Flask(__name__)

# Try importing LINE SDK (optional)
try:
    from linebot import LineBotApi, WebhookHandler
    from linebot.exceptions import InvalidSignatureError
    from linebot.models import (
        MessageEvent,
        TextMessage,
        TextSendMessage,
    )
    LINE_AVAILABLE = True
except ImportError:
    LINE_AVAILABLE = False
    print("Warning: line-bot-sdk not installed. pip install line-bot-sdk")
    # Stub classes for development
    LineBotApi = object  # type: ignore
    WebhookHandler = object  # type: ignore


class ThaistockLineBot:
    """LINE Bot that answers Thai stock questions.

    If LINE SDK is not installed, falls back to CLI interactive mode
    for development and testing.
    """

    def __init__(self):
        self._init_client()

    def _init_client(self):
        from py_thaistock import ThaistockClient
        self._client = ThaistockClient(timeout=15)

    def handle_message(self, text: str) -> str:
        """Process an incoming message and return a response.

        Understands Thai and English natural language queries.
        """
        text = text.strip()

        # Market overview
        if text.upper() in ("SET", "ตลาด", "ตลาดหุ้น", "SET INDEX", "INDEX"):
            return self._market_summary()

        # Top movers
        if any(kw in text for kw in ("หุ้นขึ้น", "ขึ้นมาก", "top gainers", "gainers")):
            return self._top_gainers()

        if any(kw in text for kw in ("หุ้นลง", "ลงมาก", "top losers", "losers")):
            return self._top_losers()

        if any(kw in text for kw in ("volume", "ปริมาณ", "ซื้อขายเยอะ")):
            return self._top_volume()

        # Compare
        if any(kw in text for kw in ("เทียบ", "เปรียบเทียบ", "compare")):
            symbols = self._extract_symbols(text)
            if len(symbols) >= 2:
                return self._compare(symbols)

        # Analyze
        if any(kw in text for kw in ("วิเคราะห์", "analyze", "analysis")):
            symbol = self._extract_first_symbol(text)
            if symbol:
                return self._analyze(symbol)

        # Single symbol → quote + quick analysis
        symbol = self._extract_first_symbol(text)
        if symbol:
            return self._quote_with_summary(symbol)

        # Help
        return self._help()

    def _market_summary(self) -> str:
        try:
            from py_thaistock.thai import ThaiClient
            tc = ThaiClient()
            try:
                market = tc.ตลาด.สรุปตลาด()
            finally:
                tc.close()

            gainers = self._client.screener.top_gainers(3)
            g_list = "\n".join(
                f"  {r['symbol']}: {r['close']} ({r['change_pct']:+.1f}%)"
                for _, r in gainers.head(3).iterrows()
            )
            return f"{market}\n\nหุ้นขึ้นมากสุด:\n{g_list}"
        except Exception as e:
            return f"ขออภัย ไม่สามารถดึงข้อมูลตลาดได้: {e}"

    def _top_gainers(self) -> str:
        try:
            df = self._client.screener.top_gainers(5)
            lines = ["หุ้นที่ขึ้นมากที่สุด 5 อันดับ:"]
            for _, r in df.iterrows():
                lines.append(f"  {r['symbol']}: {r['close']} ({r['change_pct']:+.1f}%)")
            return "\n".join(lines)
        except Exception as e:
            return f"เกิดข้อผิดพลาด: {e}"

    def _top_losers(self) -> str:
        try:
            df = self._client.screener.top_losers(5)
            lines = ["หุ้นที่ลงมากที่สุด 5 อันดับ:"]
            for _, r in df.iterrows():
                lines.append(f"  {r['symbol']}: {r['close']} ({r['change_pct']:+.1f}%)")
            return "\n".join(lines)
        except Exception as e:
            return f"เกิดข้อผิดพลาด: {e}"

    def _top_volume(self) -> str:
        try:
            df = self._client.screener.top_volume(5)
            lines = ["หุ้นที่มีปริมาณซื้อขายสูงสุด:"]
            for _, r in df.iterrows():
                lines.append(f"  {r['symbol']}: {r['close']} (Vol: {r['volume']:,.0f})")
            return "\n".join(lines)
        except Exception as e:
            return f"เกิดข้อผิดพลาด: {e}"

    def _compare(self, symbols: list[str]) -> str:
        try:
            return self._client.compare(*symbols)
        except Exception as e:
            return f"ไม่สามารถเปรียบเทียบได้: {e}"

    def _analyze(self, symbol: str) -> str:
        try:
            r = self._client.analyze(symbol)
            # Return a shorter version for LINE
            return (
                f"{r.symbol}: {r.recommendation} (Score: {r.overall_score}/100)\n"
                f"Price: {r.price} | Target: {r.target_price} | Stop: {r.stop_loss}\n"
                f"Technical: {r.technical_score}/100 | Fundamental: {r.fundamental_score}/100\n\n"
                f"Reasons to BUY:\n" + "\n".join(f"  + {b}" for b in r.reasons_to_buy[:3]) + "\n"
                f"Reasons to SELL:\n" + "\n".join(f"  - {s}" for s in r.reasons_to_sell[:3])
            )
        except Exception as e:
            return f"ไม่สามารถวิเคราะห์ {symbol} ได้: {e}"

    def _quote_with_summary(self, symbol: str) -> str:
        try:
            from py_thaistock.thai import ThaiClient
            tc = ThaiClient()
            try:
                return tc.ราคา.สรุป(symbol)
            finally:
                tc.close()
        except Exception as e:
            return f"ไม่พบข้อมูล {symbol}: {e}"

    def _help(self) -> str:
        return (
            "py-thaistock LINE Bot\n"
            "พิมพ์:\n"
            "  PTT → ราคา + สรุป\n"
            "  SET / ตลาด → ภาพรวมตลาด\n"
            "  หุ้นขึ้น → Top gainers\n"
            "  หุ้นลง → Top losers\n"
            "  วิเคราะห์ PTT → Full analysis\n"
            "  เทียบ PTT SCC → Compare"
        )

    def _extract_first_symbol(self, text: str) -> str | None:
        """Extract the first stock symbol from text."""
        import re
        text_upper = text.upper()
        # Try to find known patterns
        symbols = re.findall(r'\b([A-Z]{1,8}(?:-[FR])?)\b', text_upper)
        # Filter out common words
        stopwords = {"SET", "INDEX", "ANALYZE", "TOP", "THE", "FOR"}
        symbols = [s for s in symbols if s not in stopwords]
        return symbols[0] if symbols else None

    def _extract_symbols(self, text: str) -> list[str]:
        """Extract all stock symbols from text."""
        import re
        text_upper = text.upper()
        stopwords = {"SET", "INDEX", "ANALYZE", "TOP", "THE", "FOR", "COMPARE"}
        symbols = re.findall(r'\b([A-Z]{1,8}(?:-[FR])?)\b', text_upper)
        return [s for s in symbols if s not in stopwords]


# ── LINE Webhook (when deployed) ────────────────────────

if LINE_AVAILABLE:
    channel_secret = os.getenv("LINE_CHANNEL_SECRET", "")
    channel_token = os.getenv("LINE_CHANNEL_ACCESS_TOKEN", "")

    if channel_secret and channel_token:
        line_bot_api = LineBotApi(channel_token)
        handler = WebhookHandler(channel_secret)
        bot = ThaistockLineBot()

        @app.route("/callback", methods=["POST"])
        def callback():
            signature = request.headers.get("X-Line-Signature", "")
            body = request.get_data(as_text=True)
            try:
                handler.handle(body, signature)
            except InvalidSignatureError:
                abort(400)
            return "OK"

        @handler.add(MessageEvent, message=TextMessage)
        def handle_message(event):
            reply = bot.handle_message(event.message.text)
            line_bot_api.reply_message(
                event.reply_token,
                TextSendMessage(text=reply),
            )


# ── CLI Test Mode ───────────────────────────────────────

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        # Command line mode
        bot = ThaistockLineBot()
        text = " ".join(sys.argv[1:])
        print(bot.handle_message(text))
    elif LINE_AVAILABLE and channel_secret and channel_token:
        # LINE webhook mode
        app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
    else:
        # Interactive test mode
        print("py-thaistock LINE Bot — Test Mode")
        print("Type 'q' to quit\n")
        bot = ThaistockLineBot()
        while True:
            try:
                text = input("You: ").strip()
                if text.lower() == "q":
                    break
                if text:
                    print(f"Bot: {bot.handle_message(text)}")
                    print()
            except (KeyboardInterrupt, EOFError):
                break
        print("Goodbye!")
