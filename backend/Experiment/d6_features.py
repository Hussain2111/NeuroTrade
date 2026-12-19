
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "d6_data"

def load_csv(path):
    df = pd.read_csv(path)
    df["Date"] = pd.to_datetime(
        df["Date"].astype(str).str[:10],
        errors="raise"
    )
    if df["Date"].duplicated().any():
        raise ValueError(f"Duplicate dates in {path}")
    return df.sort_values("Date").set_index("Date")

frozen = load_csv(ROOT / "AAPL_snapshot.csv")
aapl = load_csv(DATA / "AAPL.csv")
gspc = load_csv(DATA / "GSPC.csv")
vix = load_csv(DATA / "VIX.csv")

assert len(frozen) == 500
assert frozen.index.is_monotonic_increasing
assert frozen["Close"].notna().all()

# Use downloaded prices only for warm-up dates.
# All 500 frozen prices remain authoritative.
prices = aapl["Close"].copy()
prices.loc[frozen.index] = frozen["Close"]

# Align all external observations to AAPL trading dates.
features = pd.DataFrame(index=aapl.index)
features["Close"] = prices
features["Volume"] = aapl["Volume"]
features["SP500_Close"] = gspc["Close"].reindex(aapl.index)
features["VIX"] = vix["Close"].reindex(aapl.index)

# Feature 1: daily AAPL return.
features["aapl_return"] = features["Close"].pct_change()

# Feature 2: volume relative to the trailing 20-day mean.
features["relative_volume"] = (
    features["Volume"] /
    features["Volume"].rolling(20).mean()
)

# Feature 3: trailing 20-day volatility.
features["volatility_20"] = (
    features["aapl_return"].rolling(20).std()
)

# Feature 4: S&P 500 daily return.
features["sp500_return"] = (
    features["SP500_Close"].pct_change()
)

# Feature 5: VIX closing level.
features["vix_level"] = features["VIX"]

feature_columns = [
    "aapl_return",
    "relative_volume",
    "volatility_20",
    "sp500_return",
    "vix_level",
]

# Restrict to the original frozen observation dates.
dataset = features.loc[frozen.index, ["Close"] + feature_columns].copy()

if dataset.isna().any().any():
    raise ValueError(
        f"Missing feature values:\n{dataset.isna().sum()}"
    )

if not np.isfinite(dataset.to_numpy(dtype=float)).all():
    raise ValueError("Non-finite feature values")

if not dataset.index.equals(frozen.index):
    raise ValueError("Frozen dates changed")

# Preserve the original chronological split.
dataset["split"] = (
    ["train"] * 350 +
    ["validation"] * 75 +
    ["test"] * 75
)

# Preserve the final-price discrepancy in the research log.
assert np.isclose(
    dataset.loc["2026-10-26", "Close"],
    frozen.loc["2026-10-26", "Close"]
)

output = DATA / "D6_features.csv"
dataset.to_csv(output, index_label="Date")

print("A4 FEATURE DATASET")
print("Rows:", len(dataset))
print("Columns:", feature_columns)
print("Missing values:", int(dataset.isna().sum().sum()))
print("Train:", (dataset["split"] == "train").sum())
print("Validation:", (dataset["split"] == "validation").sum())
print("Test:", (dataset["split"] == "test").sum())
print("First date:", dataset.index.min().date())
print("Last date:", dataset.index.max().date())
print("Frozen last close:", dataset.iloc[-1]["Close"])
print("Saved:", output)
