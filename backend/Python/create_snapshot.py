from pathlib import Path
from fetch_data import fetch

ticker = "AAPL"

data = fetch(ticker)

snapshot_dir = Path(__file__).resolve().parent.parent
snapshot_dir.mkdir(exist_ok=True)

snapshot_path = snapshot_dir / f"{ticker}_snapshot.csv"

data = data[["Close"]].copy()
data.index.name = "Date"
data.to_csv(snapshot_path)

print(f"Saved {len(data)} rows to {snapshot_path}")
print(f"Start: {data.index.min()}")
print(f"End: {data.index.max()}")



