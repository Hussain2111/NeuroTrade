import sys
from pathlib import Path
from fetch_data import NoMarketData, InsuffcientMarketData, MarketDataUnavailable
import json
import joblib

try:
    from keras.models import Sequential
    from keras.layers import LSTM, Dense
    from keras.callbacks import EarlyStopping
    from windows import prepare_training
    import keras

    keras.utils.set_random_seed(42)

    ticker = sys.argv[1]

    x_train, y_train, scaler = prepare_training(ticker)

    model = Sequential([
        LSTM(32, input_shape=x_train.shape[1:]),
        Dense(1)
    ])

    model.compile(optimizer='adam', loss='mse')

    early_stop = EarlyStopping(
        monitor="val_loss",
        patience = 5,
        restore_best_weights=True
    )
    history = model.fit(
        x_train,
        y_train,
        epochs=100,
        batch_size=16,
        validation_split=0.1,
        shuffle=False,
        callbacks=[early_stop],
        verbose=0
    )
    import sys

    print(
        f"Epochs completed: {len(history.history['loss'])}",
        file=sys.stderr
    )

    print(
        f"Final training loss: {history.history['loss'][-1]:.6f}",
        file=sys.stderr
    )

    print(
        f"Best validation loss: {min(history.history['val_loss']):.6f}",
        file=sys.stderr
    )

    best_epoch = min(
        range(len(history.history["val_loss"])),
        key=lambda i: history.history["val_loss"][i]
    ) + 1

    print(f"Best epoch: {best_epoch}", file=sys.stderr)
    print(
        f"Training loss at best epoch: "
        f"{history.history['loss'][best_epoch - 1]:.6f}",
        file=sys.stderr
    )
    ticker = sys.argv[1]
    out_dir = Path(__file__).resolve().parent.parent / "Artifacts"
    out_dir.mkdir(exist_ok=True)
    model.save(out_dir / f"{sys.argv[1]}_model.keras")
    joblib.dump(scaler, out_dir / f"{ticker}_scaler.pkl")

    print(json.dumps({
        "status": "success"
    }))

except MarketDataUnavailable as err:
    print(json.dumps({
            "status": "error",
            "error": {
                "code": "MARKET_DATA_UNAVAILABLE",
                "message": str(err)
            }
}))
except InsuffcientMarketData as err:
    print(json.dumps({
            "status": "error",
            "error": {
                "code": "INSUFFICIENT_DATA",
                "message": str(err)
            }
}))

except NoMarketData as err:
    print(json.dumps({
        "status": "error",
        "error": {
            "code": "INVALID_TICKER",
            "message": str(err)
        }
}))


