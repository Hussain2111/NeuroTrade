import pandas as pd

aapl = pd.read_csv("d6_data/AAPL.csv", parse_dates=["Date"])
gspc = pd.read_csv("d6_data/GSPC.csv", parse_dates=["Date"])
vix = pd.read_csv("d6_data/VIX.csv", parse_dates=["Date"])

a = set(aapl["Date"])
s = set(gspc["Date"])
v = set(vix["Date"])

print("AAPL dates missing from S&P 500:", sorted(a - s))
print("AAPL dates missing from VIX:", sorted(a - v))
print("Extra VIX dates:", sorted(v - a))
print("Invalid AAPL volume rows:", (aapl["Volume"] <= 0).sum())

frozen = pd.read_csv("AAPL_snapshot.csv")

frozen_dates = pd.to_datetime(
    frozen["Date"].str[:10]
)

downloaded_dates = pd.to_datetime(
    aapl["Date"]
).dt.normalize()

missing = sorted(set(frozen_dates) - set(downloaded_dates))

print("Frozen snapshot rows:", len(frozen))
print("Frozen dates missing:", len(missing))
print("Missing dates:", missing[:10])

frozen["Date"] = pd.to_datetime(frozen["Date"].str[:10])

comparison = frozen.merge(
    aapl[["Date", "Close"]],
    on="Date",
    how="left",
    suffixes=("_frozen", "_downloaded")
)

comparison["Difference"] = (
    comparison["Close_frozen"] - comparison["Close_downloaded"]
).abs()

print("Compared rows:", len(comparison))
print("Maximum price difference:", comparison["Difference"].max())
print("Mean price difference:", comparison["Difference"].mean())
print("Rows differing by more than $0.01:",
      (comparison["Difference"] > 0.01).sum())

discrepancies = comparison.loc[
    comparison["Difference"] > 0.01,
    ["Date", "Close_frozen", "Close_downloaded", "Difference"]
]

print(discrepancies.to_string(index=False))