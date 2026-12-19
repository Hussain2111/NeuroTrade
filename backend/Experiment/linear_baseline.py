import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
df = pd.read_csv("AAPL_snapshot.csv", index_col="Date")

data = df["Close"].to_numpy()
n = len(data)
train_end = int(n*0.70)
val_end = int(n*0.85)

lookback = 7

X, Y, target_indices = [], [], []

for i in range(lookback, val_end):
    X.append(data[i-lookback:i])
    Y.append(data[i])
    target_indices.append(i)

X = np.asarray(X)
Y = np.asarray(Y)
target_indices = np.asarray(target_indices)

train_mask = target_indices < train_end
val_mask = (target_indices >= train_end) & (target_indices < val_end)

X_train = X[train_mask]
Y_train = Y[train_mask]

X_val = X[val_mask]
Y_val = Y[val_mask]

model = LinearRegression()
model.fit(X_train, Y_train)

linear_predictions = model.predict(X_val)
naive_predictions = X_val[:,-1]

def evaluate(actual, prediction):
    errors = actual - prediction
    rmse = np.sqrt(np.mean(errors**2))
    mae = np.mean(np.abs(errors))
    return rmse, mae

linear_rmse, linear_mae = evaluate(Y_val, linear_predictions)
naive_rmse, naive_mae = evaluate(Y_val, naive_predictions)

print(f"Training windows: {len(X_train)}")
print(f"Validation observations: {len(Y_val)}")

print(f"\nLinear Regression RMSE: ${linear_rmse:.2f}")
print(f"Linear Regression MAE:  ${linear_mae:.2f}")

print(f"\nNaive RMSE: ${naive_rmse:.2f}")
print(f"Naive MAE:  ${naive_mae:.2f}")

skill = (1 - linear_rmse / naive_rmse) * 100
print(f"\nRMSE skill vs naive: {skill:+.2f}%")



from sklearn.preprocessing import MinMaxScaler
from keras.models import Sequential
from keras.layers import LSTM, Dense
from keras.callbacks import EarlyStopping
import keras

# Reproduce the existing LSTM configuration
keras.utils.set_random_seed(42)

# Fit the scaler exclusively on the training period
scaler = MinMaxScaler(feature_range=(0, 1))
scaler.fit(data[:train_end].reshape(-1, 1))

# Reuse the exact same windows and split as linear regression
X_train_scaled = scaler.transform(
    X_train.reshape(-1, 1)
).reshape(-1, lookback, 1)

Y_train_scaled = scaler.transform(
    Y_train.reshape(-1, 1)
).ravel()

X_val_scaled = scaler.transform(
    X_val.reshape(-1, 1)
).reshape(-1, lookback, 1)

model_lstm = Sequential([
    LSTM(32, input_shape=(lookback, 1)),
    Dense(1)
])

model_lstm.compile(optimizer="adam", loss="mse")

early_stop = EarlyStopping(
    monitor="val_loss",
    patience=5,
    restore_best_weights=True
)

history = model_lstm.fit(
    X_train_scaled,
    Y_train_scaled,
    epochs=100,
    batch_size=16,
    validation_split=0.1,
    shuffle=False,
    callbacks=[early_stop],
    verbose=0
)

# Predict and convert back to dollar prices
lstm_predictions_scaled = model_lstm.predict(
    X_val_scaled,
    verbose=0
)

lstm_predictions = scaler.inverse_transform(
    lstm_predictions_scaled
).ravel()

lstm_rmse, lstm_mae = evaluate(Y_val, lstm_predictions)

print("\n--- Final Validation Comparison ---")
print(f"Naive:             RMSE ${naive_rmse:.2f} | MAE ${naive_mae:.2f}")
print(f"Linear Regression: RMSE ${linear_rmse:.2f} | MAE ${linear_mae:.2f}")
print(f"LSTM:              RMSE ${lstm_rmse:.2f} | MAE ${lstm_mae:.2f}")
print(f"LSTM epochs:       {len(history.history['loss'])}")
print(f"LSTM best epoch:   {np.argmin(history.history['val_loss']) + 1}")

# Diagnostic summary — no changes to model configuration

errors = Y_val - lstm_predictions

print("\n--- LSTM Diagnostics ---")

print(f"Training price range: ${data[:train_end].min():.2f} to ${data[:train_end].max():.2f}")
print(f"Validation price range: ${Y_val.min():.2f} to ${Y_val.max():.2f}")

outside = (Y_val < data[:train_end].min()) | (Y_val > data[:train_end].max())
print(f"Validation prices outside training range: {outside.sum()} / {len(Y_val)}")

print(f"Mean signed error (actual - predicted): ${errors.mean():.2f}")
print(f"Prediction standard deviation: ${lstm_predictions.std():.2f}")
print(f"Actual standard deviation: ${Y_val.std():.2f}")

diagnostics = pd.DataFrame({
    "Actual": Y_val,
    "LSTM": lstm_predictions,
    "Naive": naive_predictions,
    "LSTM Error": errors
}, index=df.index[target_indices[val_mask]])

print("\nFirst 10 predictions:")
print(diagnostics.head(10).round(2).to_string())

print("\nLast 10 predictions:")
print(diagnostics.tail(10).round(2).to_string())

# Compare LSTM errors inside and outside the training price range

train_min = data[:train_end].min()
train_max = data[:train_end].max()

outside = (Y_val < train_min) | (Y_val > train_max)
inside = ~outside

print("\n--- Error by Price Range ---")

for label, mask in [
    ("Inside training range", inside),
    ("Outside training range", outside)
]:
    if mask.sum() == 0:
        print(f"{label}: No observations")
        continue

    lstm_rmse_group, lstm_mae_group = evaluate(
        Y_val[mask], lstm_predictions[mask]
    )

    naive_rmse_group, naive_mae_group = evaluate(
        Y_val[mask], naive_predictions[mask]
    )

    print(f"\n{label} ({mask.sum()} observations)")
    print(f"LSTM  RMSE: ${lstm_rmse_group:.2f} | MAE: ${lstm_mae_group:.2f}")
    print(f"Naive RMSE: ${naive_rmse_group:.2f} | MAE: ${naive_mae_group:.2f}")


# D1 — Training convergence diagnostics

train_losses = history.history["loss"]
val_losses = history.history["val_loss"]

print("\n--- D1: Training Convergence ---")
print(f"Epochs completed: {len(train_losses)}")
print(f"Best internal validation epoch: {np.argmin(val_losses) + 1}")

print("\nEpoch | Training Loss | Internal Validation Loss")
for i, (train_loss, val_loss) in enumerate(zip(train_losses, val_losses), start=1):
    print(f"{i:5d} | {train_loss:.8f} | {val_loss:.8f}")

print(f"\nInitial training loss: {train_losses[0]:.8f}")
print(f"Final training loss:   {train_losses[-1]:.8f}")
print(f"Lowest training loss:  {min(train_losses):.8f}")

print(f"\nInitial internal validation loss: {val_losses[0]:.8f}")
print(f"Final internal validation loss:   {val_losses[-1]:.8f}")
print(f"Lowest internal validation loss:  {min(val_losses):.8f}")

# D2 — Extrapolation response diagnostic

last_close = X_val[:, -1]
train_max = data[:train_end].max()

above = last_close > train_max
within = ~above

print("\n--- D2: Extrapolation Response ---")

for label, mask in [
    ("Last close within training maximum", within),
    ("Last close above training maximum", above)
]:
    count = mask.sum()
    print(f"\n{label}: {count} observations")

    if count == 0:
        continue

    print(f"Mean last close: ${last_close[mask].mean():.2f}")
    print(f"Mean LSTM forecast: ${lstm_predictions[mask].mean():.2f}")
    print(
        f"Mean forecast minus last close: "
        f"${(lstm_predictions[mask] - last_close[mask]).mean():.2f}"
    )

    print(
        f"Forecasts above training maximum: "
        f"{(lstm_predictions[mask] > train_max).sum()} / {count}"
    )

    lstm_rmse_group, _ = evaluate(
        Y_val[mask], lstm_predictions[mask]
    )
    naive_rmse_group, _ = evaluate(
        Y_val[mask], naive_predictions[mask]
    )

    print(f"LSTM RMSE:  ${lstm_rmse_group:.2f}")
    print(f"Naive RMSE: ${naive_rmse_group:.2f}")

print("\n--- D2: Highest Input Prices ---")

diagnostic_df = pd.DataFrame({
    "Last Close": last_close,
    "Actual": Y_val,
    "LSTM": lstm_predictions,
    "Forecast - Last Close": lstm_predictions - last_close
})

print(
    diagnostic_df.nlargest(10, "Last Close")
    .round(2)
    .to_string(index=False)
)


# D3 — Controlled lookback sensitivity experiment

print("\n--- D3: Lookback Sensitivity ---")

lookbacks = [7, 14, 30]
common_train_start = max(lookbacks)
results = []

for lb in lookbacks:
    keras.backend.clear_session()
    keras.utils.set_random_seed(42)

    X_d3, Y_d3, indices_d3 = [], [], []

    for i in range(common_train_start, val_end):
        X_d3.append(data[i - lb:i])
        Y_d3.append(data[i])
        indices_d3.append(i)

    X_d3 = np.asarray(X_d3)
    Y_d3 = np.asarray(Y_d3)
    indices_d3 = np.asarray(indices_d3)

    train_d3 = indices_d3 < train_end
    val_d3 = (indices_d3 >= train_end) & (indices_d3 < val_end)

    X_train_d3 = X_d3[train_d3]
    Y_train_d3 = Y_d3[train_d3]
    X_val_d3 = X_d3[val_d3]
    Y_val_d3 = Y_d3[val_d3]

    scaler_d3 = MinMaxScaler(feature_range=(0, 1))
    scaler_d3.fit(data[:train_end].reshape(-1, 1))

    X_train_scaled_d3 = scaler_d3.transform(
        X_train_d3.reshape(-1, 1)
    ).reshape(-1, lb, 1)

    Y_train_scaled_d3 = scaler_d3.transform(
        Y_train_d3.reshape(-1, 1)
    ).ravel()

    X_val_scaled_d3 = scaler_d3.transform(
        X_val_d3.reshape(-1, 1)
    ).reshape(-1, lb, 1)

    model_d3 = Sequential([
        keras.Input(shape=(lb, 1)),
        LSTM(32),
        Dense(1)
    ])

    model_d3.compile(optimizer="adam", loss="mse")

    history_d3 = model_d3.fit(
        X_train_scaled_d3,
        Y_train_scaled_d3,
        epochs=100,
        batch_size=16,
        validation_split=0.1,
        shuffle=False,
        callbacks=[
            EarlyStopping(
                monitor="val_loss",
                patience=5,
                restore_best_weights=True
            )
        ],
        verbose=0
    )

    predictions_scaled_d3 = model_d3.predict(
        X_val_scaled_d3, verbose=0
    )

    predictions_d3 = scaler_d3.inverse_transform(
        predictions_scaled_d3
    ).ravel()

    rmse_d3, mae_d3 = evaluate(Y_val_d3, predictions_d3)

    results.append({
        "Lookback": lb,
        "Training Windows": len(X_train_d3),
        "RMSE": rmse_d3,
        "MAE": mae_d3,
        "Epochs": len(history_d3.history["loss"]),
        "Best Epoch": np.argmin(
            history_d3.history["val_loss"]
        ) + 1
    })

print("\n--- D3 Results ---")
print(pd.DataFrame(results).round(3).to_string(index=False))

print(f"\nNaive baseline RMSE: ${naive_rmse:.2f}")
print(f"Naive baseline MAE:  ${naive_mae:.2f}")


# D4 — Training-history sensitivity

print("\n--- D4: Training-History Sensitivity ---")

history_sizes = [150, 250, 350]
lookback_d4 = 7
results_d4 = []

for history_size in history_sizes:
    keras.backend.clear_session()
    keras.utils.set_random_seed(42)

    start_idx = train_end - history_size

    X_train_d4 = []
    Y_train_d4 = []

    for i in range(start_idx + lookback_d4, train_end):
        X_train_d4.append(data[i - lookback_d4:i])
        Y_train_d4.append(data[i])

    X_train_d4 = np.asarray(X_train_d4)
    Y_train_d4 = np.asarray(Y_train_d4)

    X_val_d4 = X_val
    Y_val_d4 = Y_val

    scaler_d4 = MinMaxScaler(feature_range=(0, 1))
    scaler_d4.fit(data[:train_end].reshape(-1, 1))

    X_train_scaled_d4 = scaler_d4.transform(
        X_train_d4.reshape(-1, 1)
    ).reshape(-1, lookback_d4, 1)

    Y_train_scaled_d4 = scaler_d4.transform(
        Y_train_d4.reshape(-1, 1)
    ).ravel()

    X_val_scaled_d4 = scaler_d4.transform(
        X_val_d4.reshape(-1, 1)
    ).reshape(-1, lookback_d4, 1)

    model_d4 = Sequential([
        keras.Input(shape=(lookback_d4, 1)),
        LSTM(32),
        Dense(1)
    ])

    model_d4.compile(optimizer="adam", loss="mse")

    history_d4 = model_d4.fit(
        X_train_scaled_d4,
        Y_train_scaled_d4,
        epochs=100,
        batch_size=16,
        validation_split=0.1,
        shuffle=False,
        callbacks=[
            EarlyStopping(
                monitor="val_loss",
                patience=5,
                restore_best_weights=True
            )
        ],
        verbose=0
    )

    predictions_scaled_d4 = model_d4.predict(
        X_val_scaled_d4,
        verbose=0
    )

    predictions_d4 = scaler_d4.inverse_transform(
        predictions_scaled_d4
    ).ravel()

    rmse_d4, mae_d4 = evaluate(
        Y_val_d4, predictions_d4
    )

    results_d4.append({
        "History": history_size,
        "Training Windows": len(X_train_d4),
        "RMSE": rmse_d4,
        "MAE": mae_d4,
        "Epochs": len(history_d4.history["loss"]),
        "Best Epoch": np.argmin(
            history_d4.history["val_loss"]
        ) + 1
    })

print("\n--- D4 Results ---")
print(pd.DataFrame(results_d4).round(3).to_string(index=False))

print(f"\nNaive baseline RMSE: ${naive_rmse:.2f}")
print(f"Naive baseline MAE:  ${naive_mae:.2f}")


# D5 — Absolute prices vs simple returns

print("\n--- D5: Absolute Prices vs Returns ---")

keras.backend.clear_session()
keras.utils.set_random_seed(42)

lookback_d5 = 7

# Return at index t describes the change from t-1 to t.
returns_d5 = np.full(len(data), np.nan, dtype=float)
returns_d5[1:] = data[1:] / data[:-1] - 1.0

X_returns_d5 = []
Y_returns_d5 = []
target_indices_d5 = []

# Start at index 8 so every input contains 7 valid returns.
for i in range(lookback_d5 + 1, val_end):
    X_returns_d5.append(
        returns_d5[i - lookback_d5:i]
    )
    Y_returns_d5.append(returns_d5[i])
    target_indices_d5.append(i)

X_returns_d5 = np.asarray(X_returns_d5)
Y_returns_d5 = np.asarray(Y_returns_d5)
target_indices_d5 = np.asarray(target_indices_d5)

train_mask_d5 = target_indices_d5 < train_end
val_mask_d5 = (
    (target_indices_d5 >= train_end)
    & (target_indices_d5 < val_end)
)

X_train_returns = X_returns_d5[train_mask_d5]
Y_train_returns = Y_returns_d5[train_mask_d5]

X_val_returns = X_returns_d5[val_mask_d5]
Y_val_returns = Y_returns_d5[val_mask_d5]

# Fit on training-period returns only.
scaler_returns = MinMaxScaler(feature_range=(0, 1))
scaler_returns.fit(
    returns_d5[1:train_end].reshape(-1, 1)
)

X_train_returns_scaled = scaler_returns.transform(
    X_train_returns.reshape(-1, 1)
).reshape(-1, lookback_d5, 1)

Y_train_returns_scaled = scaler_returns.transform(
    Y_train_returns.reshape(-1, 1)
).ravel()

X_val_returns_scaled = scaler_returns.transform(
    X_val_returns.reshape(-1, 1)
).reshape(-1, lookback_d5, 1)

model_returns = Sequential([
    keras.Input(shape=(lookback_d5, 1)),
    LSTM(32),
    Dense(1)
])

model_returns.compile(
    optimizer="adam",
    loss="mse"
)

history_returns = model_returns.fit(
    X_train_returns_scaled,
    Y_train_returns_scaled,
    epochs=100,
    batch_size=16,
    validation_split=0.1,
    shuffle=False,
    callbacks=[
        EarlyStopping(
            monitor="val_loss",
            patience=5,
            restore_best_weights=True
        )
    ],
    verbose=0
)

predicted_returns_scaled = model_returns.predict(
    X_val_returns_scaled,
    verbose=0
)

predicted_returns = scaler_returns.inverse_transform(
    predicted_returns_scaled
).ravel()

# Reconstruct closing prices from the latest known close.
previous_close_d5 = data[target_indices_d5[val_mask_d5] - 1]
actual_close_d5 = data[target_indices_d5[val_mask_d5]]

predicted_close_d5 = previous_close_d5 * (
    1.0 + predicted_returns
)

returns_rmse, returns_mae = evaluate(
    actual_close_d5,
    predicted_close_d5
)

print("\n--- D5 Results ---")
print(
    f"Original price LSTM: RMSE ${lstm_rmse:.3f} "
    f"| MAE ${lstm_mae:.3f}"
)
print(
    f"Return-based LSTM:   RMSE ${returns_rmse:.3f} "
    f"| MAE ${returns_mae:.3f}"
)
print(
    f"Naive baseline:      RMSE ${naive_rmse:.3f} "
    f"| MAE ${naive_mae:.3f}"
)

print(f"\nReturn training windows: {len(X_train_returns)}")
print(f"Validation observations: {len(X_val_returns)}")
print(f"Return model epochs: {len(history_returns.history['loss'])}")
print(
    "Return model best epoch:",
    np.argmin(history_returns.history["val_loss"]) + 1
)

print(
    "Mean predicted return:",
    f"{predicted_returns.mean() * 100:.4f}%"
)
print(
    "Mean actual return:",
    f"{Y_val_returns.mean() * 100:.4f}%"
)
