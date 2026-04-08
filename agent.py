"""
Financial analysis agent for Indian equities.

Pulls real market data from AngelOne SmartAPI, sends it to Claude,
and gets back a structured analysis with trend, support/resistance,
volume analysis, and a plain English summary.

Usage:
    python agent.py
    python agent.py --symbol TCS --token 11536
"""

import argparse
import json
import sys

from google import genai
from google.genai import types

import config
from fetch_data import fetch_candles

# --- Claude setup ---

SYSTEM_PROMPT = """You are a financial analyst specializing in Indian equities (NSE/BSE).

You analyze stock price data and provide clear technical analysis. 
You must explain the current state of the stock in highly simple, everyday language 
that a completely common man with no financial background can easily understand. 
Avoid complex jargon unless you explain it simply.

When given OHLCV data, you analyze:
- Price trend (direction, momentum, key patterns)
- Support and resistance levels (based on price action, not arbitrary round numbers)
- Volume patterns (is volume confirming or diverging from price?)
- Any notable patterns (breakouts, consolidations, reversals)

You MUST respond with ONLY a valid JSON object. No markdown, no code fences, no explanation
outside the JSON. The JSON must have exactly these fields:

{
    "trend": "bullish" | "bearish" | "sideways",
    "support": <number — key support level>,
    "resistance": <number — key resistance level>,
    "avg_volume": <number — average daily volume>,
    "volume_trend": "increasing" | "decreasing" | "stable",
    "summary": "<3-4 sentences explaining the situation in extremely simple, beginner-friendly terms avoiding complex financial jargon>",
    "confidence": "high" | "medium" | "low"
}"""


def format_candles_for_prompt(candles: list, symbol: str) -> str:
    """Format candle data as a readable text table for Claude."""
    lines = [f"Stock: {symbol} (NSE) - Last {len(candles)} trading days\n"]
    lines.append(f"{'Date':<12} {'Open':>10} {'High':>10} {'Low':>10} {'Close':>10} {'Volume':>12}")
    lines.append("-" * 68)

    for candle in candles:
        date_str = candle[0][:10] if isinstance(candle[0], str) else str(candle[0])[:10]
        lines.append(
            f"{date_str:<12} {candle[1]:>10.2f} {candle[2]:>10.2f} "
            f"{candle[3]:>10.2f} {candle[4]:>10.2f} {candle[5]:>12,}"
        )

    return "\n".join(lines)


def analyze_stock(candles: list, symbol: str) -> dict:
    """
    Send stock data to Claude and get back a structured analysis.

    Returns a dict with trend, support, resistance, volume info, summary, and confidence.
    """
    if not config.GEMINI_API_KEY:
        print("GEMINI_API_KEY is not set in .env")
        sys.exit(1)

    client = genai.Client(api_key=config.GEMINI_API_KEY)

    data_table = format_candles_for_prompt(candles, symbol)
    user_message = (
        f"Here is the recent daily OHLCV data for {symbol}:\n\n"
        f"{data_table}\n\n"
        f"Analyze this data. What's the trend? Where are support and resistance? "
        f"What's volume telling us? Give me your read."
    )

    print("Sending data to Gemini for analysis...")

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=user_message,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
            )
        )
    except Exception as e:
        print(f"Gemini API call failed: {e}")
        sys.exit(1)

    # Parse the JSON response
    raw_text = response.text.strip()

    # Handle cases where Gemini wraps JSON in code fences
    if raw_text.startswith("```json"):
        raw_text = raw_text.split("\n", 1)[1]  # remove first line
        raw_text = raw_text.rsplit("```", 1)[0]  # remove last fence
        raw_text = raw_text.strip()
    elif raw_text.startswith("```"):
        raw_text = raw_text.split("\n", 1)[1]
        raw_text = raw_text.rsplit("```", 1)[0]
        raw_text = raw_text.strip()

    try:
        analysis = json.loads(raw_text)
    except json.JSONDecodeError:
        print("Gemini returned something that isn't valid JSON:")
        print(raw_text[:500])
        sys.exit(1)

    return analysis


def print_report(analysis: dict, symbol: str) -> None:
    """Print a clean analysis report to the terminal."""
    border = "=" * 50

    print(f"\n{border}")
    print(f"  ANALYSIS REPORT: {symbol}")
    print(border)
    print()
    print(f"  Trend:          {analysis['trend'].upper()}")
    print(f"  Confidence:     {analysis['confidence'].capitalize()}")
    print()
    print(f"  Support:        Rs.{analysis['support']:,.2f}")
    print(f"  Resistance:     Rs.{analysis['resistance']:,.2f}")
    print()
    print(f"  Avg Volume:     {analysis['avg_volume']:,.0f}")
    print(f"  Volume Trend:   {analysis['volume_trend'].capitalize()}")
    print()

    # Word-wrap the summary at ~60 chars
    summary = analysis["summary"]
    words = summary.split()
    lines = []
    current_line = " "
    for word in words:
        if len(current_line) + len(word) + 1 > 60:
            lines.append(current_line)
            current_line = "  " + word
        else:
            current_line += " " + word
    lines.append(current_line)

    print("  Summary:")
    for line in lines:
        print(f" {line}")
    print()
    print(border)


def main():
    parser = argparse.ArgumentParser(description="AI-powered stock analysis for Indian markets")
    parser.add_argument("--symbol", default=None, help="Stock symbol")
    args = parser.parse_args()

    symbol = args.symbol
    if not symbol:
        symbol = input("\nWhich stock would you like to analyze? (e.g., RELIANCE, TCS, INFY): ").strip().upper()
        if not symbol:
            print("No stock symbol provided. Exiting.")
            sys.exit(1)

    candles = fetch_candles(symbol=symbol)

    if not candles:
        print("No data to analyze.")
        sys.exit(1)

    analysis = analyze_stock(candles, symbol)
    print_report(analysis, symbol)


if __name__ == "__main__":
    main()
