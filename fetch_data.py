"""
Fetches historical OHLCV candle data from Yahoo Finance (yfinance).

Usage:
    # Default (RELIANCE.NS, 30 days)
    python fetch_data.py

    # Specify a stock
    python fetch_data.py --symbol INFY
"""

import argparse
import sys
import yfinance as yf
from typing import Optional

def fetch_candles(
    symbol: str = "RELIANCE",
    exchange: str = "NS",
    interval: str = "1d",
    days: int = 30,
) -> Optional[list]:
    """
    Fetch historical candle data for an Indian stock via yfinance.
    """
    ticker = f"{symbol}.{exchange}"
    print(f"Fetching {days} days of data for {ticker} via yfinance...")
    
    try:
        # Some yfinance calls like .history() return a pandas DataFrame
        data = yf.Ticker(ticker).history(period=f"{days}d", interval=interval)
    except Exception as e:
        print(f"yfinance failed: {e}")
        return None
        
    if data.empty:
        print("No data found. Is the symbol correct and traded on NSE?")
        return None
        
    candles = []
    for index, row in data.iterrows():
        # index is a pandas Timestamp
        date_str = str(index.date()) + "T00:00:00+05:30"
        candles.append([
            date_str,
            float(row['Open']),
            float(row['High']),
            float(row['Low']),
            float(row['Close']),
            int(row['Volume'])
        ])
        
    return candles

def print_candles(candles: list, symbol: str) -> None:
    """Print candle data as a clean table."""
    header = f"{'Date':<12} {'Open':>10} {'High':>10} {'Low':>10} {'Close':>10} {'Volume':>12}"
    separator = "-" * len(header)

    print(f"\n{symbol} - Daily OHLCV ({len(candles)} candles)\n")
    print(header)
    print(separator)

    for candle in candles:
        # candle format: [timestamp, open, high, low, close, volume]
        date_str = str(candle[0])[:10]
        open_p = candle[1]
        high_p = candle[2]
        low_p = candle[3]
        close_p = candle[4]
        volume = candle[5]

        print(
            f"{date_str:<12} {open_p:>10.2f} {high_p:>10.2f} "
            f"{low_p:>10.2f} {close_p:>10.2f} {volume:>12,}"
        )

def main():
    parser = argparse.ArgumentParser(description="Fetch stock candle data from yfinance")
    parser.add_argument("--symbol", default="RELIANCE", help="Stock symbol (default: RELIANCE)")
    parser.add_argument("--days", type=int, default=30, help="Days of history (default: 30)")
    args = parser.parse_args()

    candles = fetch_candles(symbol=args.symbol, days=args.days)

    if candles:
        print_candles(candles, args.symbol)
        print(f"\nFetched {len(candles)} candles.")
    else:
        print("Failed to fetch data.")
        sys.exit(1)

if __name__ == "__main__":
    main()
