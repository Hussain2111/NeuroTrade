from sklearn.preprocessing import MinMaxScaler
from fetch_data import fetch
import numpy as np
import sys


def prepare_training(ticker):
    data = fetch(ticker)
    df = data[["Close"]].values

    train_size = int(len(df)*0.90)
    timesteps = 7

    scaler = MinMaxScaler(feature_range = (0,1))
    train_scaled = scaler.fit_transform(df[:train_size])
    train_data = train_scaled

    x_train, y_train = [], []

    for i in range(timesteps, len(train_data)):
        x_train.append(train_data[i-timesteps:i, 0])
        y_train.append(train_data[i, 0])

    x_train, y_train = np.array(x_train).reshape(-1, timesteps, 1), np.array(y_train)

    return x_train, y_train, scaler

def prepare_prediction(ticker, scaler):
    data = fetch(ticker)
    df = data[["Close"]].values

    train_size = int(len(df)*0.90)
    timesteps = 7

    scaled = scaler.transform(df)

    test_data = scaled[train_size - timesteps:] 

    x_test, y_test = [], []

    for i in range(timesteps, len(test_data)):
        x_test.append(test_data[i-timesteps:i, 0])
        y_test.append(test_data[i, 0])

    x_test = np.array(x_test).reshape(-1, timesteps, 1)
    y_test = np.array(y_test)

    recent = scaled[-timesteps:].reshape(1, timesteps, 1)

    return x_test, y_test, recent








