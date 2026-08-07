import pandas as pd
import os

DATA_DIR = "data"
PRICE_FILE = f"{DATA_DIR}/btc_price.csv"
SENTIMENT_FILE = f"{DATA_DIR}/btc_news_raw.csv"
OUTPUT_FILE = f"{DATA_DIR}/btc_with_sentiment.csv"

# ----------------- 1. Baca harga (format sudah pasti bersih) -----------------
price = pd.read_csv(PRICE_FILE)
# Pastikan nama kolom 'date'
if 'date' not in price.columns:
    # Jika ternyata masih bermasalah, rename kolom pertama
    price.rename(columns={price.columns[0]: 'date'}, inplace=True)
price['date'] = pd.to_datetime(price['date'])
price.set_index('date', inplace=True)

# ----------------- 2. Baca sentimen -----------------
try:
    sentiment = pd.read_csv(SENTIMENT_FILE)
except FileNotFoundError:
    sentiment = pd.DataFrame(columns=['date', 'sentiment'])

# ----------------- 3. Gabungkan -----------------
if sentiment.empty:
    print("Data sentimen kosong. Menambahkan sentimen default = 0.")
    price["avg_sentiment"] = 0.0
    price.to_csv(OUTPUT_FILE)
    print("Data siap (hanya harga).")
else:
    if 'date' not in sentiment.columns:
        sentiment.rename(columns={sentiment.columns[0]: 'date'}, inplace=True)
    sentiment['date'] = pd.to_datetime(sentiment['date'])

    # Rata-rata sentimen per hari
    daily_sent = sentiment.groupby("date")["sentiment"].mean().reset_index()
    daily_sent.columns = ["date", "avg_sentiment"]

    # Gabung
    price_reset = price.reset_index()  # agar date jadi kolom biasa
    df = price_reset.merge(daily_sent, on="date", how="left")
    df.set_index("date", inplace=True)

    # Isi NaN
    df["avg_sentiment"] = df["avg_sentiment"].ffill().fillna(0.0)
    df.to_csv(OUTPUT_FILE)
    print(f"Data siap: {len(df)} baris dengan fitur harga + sentimen.")

print("Preprocessing selesai.")