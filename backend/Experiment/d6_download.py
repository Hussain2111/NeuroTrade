
from pathlib import Path

import pandas as pd
import yfinance as yf

START = "2024-09-01"   # Extra history for rolling features
END = "2026-10-27"     # Exclusive; includes October 26
OUTPUT = Path("d6_data")
OUTPUT.mkdir(exist_ok=True)

SOURCES = {
    "AAPL": ["Volume", "Close"],
    "^GSPC": ["Close"],
    "^VIX": ["Close"],
}

for ticker, columns in SOURCES.items():
    print(f"\nDownloading {ticker}...")

    data = yf.download(
        ticker,
        start=START,
        end=END,
        interval="1d",
        auto_adjust=True,
        progress=False,
        threads=False,
    )

    if data.empty:
        raise RuntimeError(f"No data returned for {ticker}")

    if isinstance(data.columns, pd.MultiIndex):
        data = data.xs(ticker, axis=1, level="Ticker")

    missing = set(columns) - set(data.columns)
    if missing:
        raise RuntimeError(f"{ticker}: missing columns {missing}")

    data = data[columns].copy()
    data.index = pd.to_datetime(data.index).tz_localize(None)
    data.index.name = "Date"

    if data.index.has_duplicates:
        raise RuntimeError(f"{ticker}: duplicate dates")

    if not data.index.is_monotonic_increasing:
        raise RuntimeError(f"{ticker}: dates not sorted")

    if data.isna().any().any():
        raise RuntimeError(f"{ticker}: missing values")

    filename = ticker.replace("^", "") + ".csv"
    data.to_csv(OUTPUT / filename)

    print(f"Rows: {len(data)}")
    print(f"First date: {data.index.min().date()}")
    print(f"Last date:  {data.index.max().date()}")
    print(f"Saved: {OUTPUT / filename}")

print("\nA2 download attempt completed.")
