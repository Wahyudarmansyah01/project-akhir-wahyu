import numpy as np
import yfinance as yf
import joblib
from sklearn.preprocessing import MinMaxScaler
import os

os.makedirs('models', exist_ok=True)

print("Mendownload data untuk retrain scaler...")
btc = yf.download('BTC-USD', start='2020-01-01', end='2024-01-01')
prices = btc['Close'].values.reshape(-1, 1)

# Retrain scaler price
print("Retraining scaler price...")
scaler_price = MinMaxScaler(feature_range=(0, 1))
scaler_price.fit(prices)
joblib.dump(scaler_price, 'models/scaler_price.pkl')
print(f"Scaler price saved. Min: {prices.min():.2f}, Max: {prices.max():.2f}")

# Retrain scaler sentiment (dummy range -1 to 1)
print("Retraining scaler sentiment...")
sample_sentiments = np.array([[-1], [0], [1]])
scaler_sentiment = MinMaxScaler(feature_range=(0, 1))
scaler_sentiment.fit(sample_sentiments)
joblib.dump(scaler_sentiment, 'models/scaler_sentiment.pkl')
print("Scaler sentiment saved")

print("\nScalers berhasil di-retrain dengan versi scikit-learn yang sesuai!")