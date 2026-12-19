from pathlib import Path
import keras
import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
from keras.callbacks import EarlyStopping

ROOT = Path(__file__).resolve().parent
data  = ROOT / "d6_data" / "D6_features.csv"

FEATURES = [
    "aapl_return",
    "relative_volume",
    "volatility_20",
    "sp500_return",
    "vix_level",
]

lookback = 7
train_end = 350
val_end = 425

keras.utils.set_random_seed(42)

df = pd.read_csv(data, parse_dates=["Date"])
assert len(df) == 500
assert df["split"].tolist() == (
    ["train"] * 350 +
    ["validation"] * 75 +
    ["test"] * 75
)

working = df.iloc[:val_end].copy()
features = working[FEATURES].to_numpy(dtype=float)
closes = working["Close"].to_numpy(dtype=float)

x, y, indices = [], [], []

for i in range(lookback + 1, val_end):
    x.append(features[i - lookback:i])
    y.append(features[i, 0])
    indices.append(i)

x = np.asarray(x)
y = np.asarray(y)
indices = np.asarray(indices)

train_mask = indices < train_end
val_mask = (indices >= train_end) & (indices < val_end)

x_train, y_train = x[train_mask], y[train_mask]
x_val, y_val = x[val_mask], y[val_mask]

features_scaler = MinMaxScaler()
features_scaler.fit(features[:train_end])

def scale_windows(windows):
    shape = windows.shape
    windows = windows.reshape(-1, len(FEATURES))
    scaled = features_scaler.transform(windows)
    return scaled.reshape(shape)

X_train_scaled = scale_windows(x_train)
X_val_scaled = scale_windows(x_val)

target_scaler = MinMaxScaler()
target_scaler.fit(features[1:train_end, 0].reshape(-1, 1))

y_train_scaled = target_scaler.transform(y_train.reshape(-1, 1)).ravel()

model = keras.Sequential([
    keras.Input(shape=(lookback, len(FEATURES))),
    keras.layers.LSTM(32),
    keras.layers.Dense(1)
])

model.compile(optimizer='adam', loss='mse')

history = model.fit(
    X_train_scaled,
    y_train_scaled,
    epochs=100,
    batch_size=16,
    validation_split=0.1,
    shuffle=False,
    callbacks=[
        EarlyStopping(
            monitor="val_loss",
            patience=5,
            restore_best_weights=True,
        )
    ],
    verbose=0,
)


predicted_scaled = model.predict(X_val_scaled, verbose=0)
predicted_returns = target_scaler.inverse_transform(predicted_scaled).ravel()

previous_close = closes[indices[val_mask] - 1]
actual_closes = closes[indices[val_mask]]
predicted_closes = previous_close * (1 + predicted_returns)

naive_closes = previous_close.copy()

def evaluate(actual, predicted):
    errors = actual - predicted
    rmse = np.sqrt(np.mean((errors) ** 2))
    mae = np.mean(np.abs(errors))
    return rmse, mae

rmse, mae = evaluate(actual_closes, predicted_closes)
naive_rmse, naive_mae = evaluate(actual_closes, naive_closes)

print("\n--- D6-E1: Five-Feature Return LSTM ---")
print("Training windows:", len(X_train_scaled))
print("Validation observations:", len(X_val_scaled))
print("Input shape:", X_train_scaled.shape)
print("Epochs completed:", len(history.history["loss"]))
print(
    "Best internal validation epoch:",
    np.argmin(history.history["val_loss"]) + 1,
)

print(f"\nMultivariate LSTM RMSE: ${rmse:.3f}")
print(f"Multivariate LSTM MAE:  ${mae:.3f}")
print(f"Naive baseline RMSE:   ${naive_rmse:.3f}")
print(f"Naive baseline MAE:    ${naive_mae:.3f}")

skill = (1 - rmse / naive_rmse) * 100
print(f"RMSE skill vs naive: {skill:+.2f}%")

print(
    "Mean predicted return:",
    f"{predicted_returns.mean() * 100:.4f}%",
)
print(
    "Mean actual return:",
    f"{y_val.mean() * 100:.4f}%",
)
