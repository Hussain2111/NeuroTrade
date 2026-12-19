import pandas as pd

df = pd.read_csv("AAPL_snapshot.csv", index_col="Date", parse_dates=True)

n = len(df)

train_end = int(n * 0.70)
val_end = int(n * 0.85)

train = df.iloc[:train_end]
val = df.iloc[train_end:val_end]
test = df.iloc[val_end:]

for name, subset in [("Training", train),("Validate", val),("Test", test)]:
    print(
        f"{name}: {len(subset)} rows,"
        f"{subset.index[0]} -> {subset.index[-1]}"
    )