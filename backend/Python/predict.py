import json
import sys
import datetime
from pathlib import Path
from fetch_data import NoMarketData, InsuffcientMarketData, MarketDataUnavailable
import joblib

try:
    from windows import prepare_prediction
    import numpy as np
    from keras.models import load_model

    ticker = sys.argv[1]
    out_dir = Path(__file__).resolve().parent.parent / "Artifacts"
    out_dir.mkdir(exist_ok=True)

    model = load_model(out_dir / f"{ticker}_model.keras")
    scaler = joblib.load(out_dir / f"{ticker}_scaler.pkl")

    x_test, y_test, recent = prepare_prediction(ticker, scaler)

    predictions = model.predict(x_test, verbose=0)
    naive_pred = x_test[:,-1,0].reshape(-1,1)

    predictions = scaler.inverse_transform(predictions)
    naive_pred = scaler.inverse_transform(naive_pred)
    y_test = scaler.inverse_transform(y_test.reshape(-1, 1))

    predictions_rmse = np.sqrt(np.mean((y_test-predictions)**2)).round(2)
    naive_rmse = np.sqrt(np.mean((y_test-naive_pred)**2)).round(2)

    next_day_scaled = model.predict(recent, verbose=0)
    next_day_price = scaler.inverse_transform(next_day_scaled)[0, 0]

    response = {
        "status": "success",
        "data": {
            "next_day_price": round(float(next_day_price), 2),
            "rmse": float(predictions_rmse),
            "naive": float(naive_rmse),
            "timestamp": datetime.datetime.now(
                datetime.timezone.utc
            ).isoformat(),
        },
    }

    print(json.dumps(response))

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
