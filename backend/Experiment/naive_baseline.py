import pandas as pd
import numpy as np

df = pd.read_csv("AAPL_snapshot.csv", index_col="Date", parse_dates=True)

n = len(df)

train_end = int(n * 0.70)
val_end = int(n * 0.85)

actual = df["Close"].iloc[train_end:val_end].to_numpy()

predicted = df["Close"].shift(1).iloc[train_end:val_end].to_numpy()

rmse = np.sqrt(np.mean((actual-predicted)**2))
mae = np.mean(np.abs(actual-predicted))

print(f"Validation observations: {len(actual)}")
print(f"Naive RMSE: ${rmse:.2f}")
print(f"Naive MAE: ${mae:.2f}")

errors = pd.DataFrame({
    "Actual": actual,
    "Predicted": predicted,
    "Absolute Error": np.abs(actual - predicted)
}, index=df.index[train_end:val_end])

print("\nLargest prediction errors:")
print(errors.nlargest(10, "Absolute Error").round(2))

