import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
import joblib
import os
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, LSTM, Dense, Attention, Concatenate, Lambda
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import EarlyStopping

# ---------- Konfigurasi ----------
SEQ_LEN = 60
BATCH_SIZE = 32
EPOCHS = 50
DATA_PATH = "data/btc_with_sentiment.csv"
MODEL_DIR = "models"
os.makedirs(MODEL_DIR, exist_ok=True)

# ---------- 1. Load & Scaling Data ----------
df = pd.read_csv(DATA_PATH, index_col="date")
prices = df[["price"]].values
sentiments = df[["avg_sentiment"]].values

scaler_price = MinMaxScaler(feature_range=(0, 1))
scaler_sentiment = MinMaxScaler(feature_range=(0, 1))

scaled_price = scaler_price.fit_transform(prices)
scaled_sentiment = scaler_sentiment.fit_transform(sentiments)
scaled_data = np.hstack((scaled_price, scaled_sentiment))

joblib.dump(scaler_price, f"{MODEL_DIR}/scaler_price.pkl")
joblib.dump(scaler_sentiment, f"{MODEL_DIR}/scaler_sentiment.pkl")

# ---------- 2. Buat Sequence ----------
def create_sequences(data, seq_len):
    X, y = [], []
    for i in range(seq_len, len(data)):
        X.append(data[i-seq_len:i, :])
        y.append(data[i, 0])
    return np.array(X), np.array(y)

X, y = create_sequences(scaled_data, SEQ_LEN)
print(f"Total sequences: {len(X)}")

split_idx = int(0.8 * len(X))
X_train, y_train = X[:split_idx], y[:split_idx]
X_test, y_test = X[split_idx:], y[split_idx:]

# ---------- 3. Bangun Model (tanpa slicing eksplisit) ----------
input_layer = Input(shape=(SEQ_LEN, 2))
lstm_out = LSTM(64, return_sequences=True)(input_layer)

# Attention layer
attention_out = Attention(use_scale=True)([lstm_out, lstm_out])

# Ambil timestep terakhir dengan Lambda (hindari GetItem)
last_lstm = Lambda(lambda x: x[:, -1, :])(lstm_out)
last_att = Lambda(lambda x: x[:, -1, :])(attention_out)

concat = Concatenate()([last_lstm, last_att])
output = Dense(1)(concat)

model = Model(inputs=input_layer, outputs=output)
model.compile(optimizer=Adam(learning_rate=0.001), loss="mse")
model.summary()

# ---------- 4. Training ----------
early_stop = EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True)
history = model.fit(
    X_train, y_train,
    epochs=EPOCHS,
    batch_size=BATCH_SIZE,
    validation_data=(X_test, y_test),
    callbacks=[early_stop],
    verbose=1
)

# ---------- 5. Simpan Model (.keras) ----------
SAVED_MODEL_PATH = os.path.join(MODEL_DIR, "btc_lstm_attention.keras")
model.save(SAVED_MODEL_PATH)
print(f"Model disimpan di {SAVED_MODEL_PATH}")