import yfinance as yf
import pandas as pd
import requests
from textblob import TextBlob
from datetime import datetime, timedelta
import time
import os

# ---------- Konfigurasi ----------
START_DATE = "2020-01-01"
END_DATE = "2024-01-01"
CRYPTOPANIC_TOKEN = "YOUR_CRYPTOPANIC_TOKEN"  # Ganti jika ada
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

# ---------- 1. Harga Bitcoin ----------
print("Mengunduh data harga Bitcoin...")
btc_raw = yf.download("BTC-USD", start=START_DATE, end=END_DATE)

# Normalisasi: beberapa versi yfinance mengembalikan DataFrame dengan MultiIndex kolom
if isinstance(btc_raw.columns, pd.MultiIndex):
    # Ambil hanya kolom 'Close'
    btc_close = btc_raw['Close']   # hasilnya DataFrame dengan satu kolom 'Close'
    btc = btc_close.rename(columns={'Close': 'price'})
elif isinstance(btc_raw, pd.Series):
    # Jika hanya Series, ubah ke DataFrame
    btc = btc_raw.to_frame(name='price')
else:
    # DataFrame biasa, cari kolom 'Close'
    btc = btc_raw[['Close']].rename(columns={'Close': 'price'})

# Bersihkan index
btc.index = pd.to_datetime(btc.index).date
btc.index.name = 'date'

# Simpan CSV bersih: hanya dua kolom date, price
btc.reset_index(inplace=True)
btc.to_csv(f"{DATA_DIR}/btc_price.csv", index=False, header=['date', 'price'])
print(f"Data harga disimpan: {len(btc)} hari")

# ---------- 2. Sentimen Berita ----------
def get_news_sentiment(start_date, end_date):
    all_news = []
    current_date = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date, "%Y-%m-%d")
    if not CRYPTOPANIC_TOKEN or CRYPTOPANIC_TOKEN == "YOUR_CRYPTOPANIC_TOKEN":
        print("Token CryptoPanic tidak disetel. Sentimen akan bernilai 0.")
        return pd.DataFrame(columns=['date', 'title', 'sentiment'])

    while current_date <= end_dt:
        date_str = current_date.strftime("%Y-%m-%d")
        params = {
            "auth_token": CRYPTOPANIC_TOKEN,
            "currencies": "BTC",
            "public": "true",
            "filter": "news",
            "limit": 100,
            "created_at": date_str
        }
        try:
            resp = requests.get("https://cryptopanic.com/api/v1/posts/", params=params)
            data = resp.json()
            for post in data.get("results", []):
                title = post["title"]
                blob = TextBlob(title)
                sentiment = blob.sentiment.polarity
                all_news.append({
                    "date": post["created_at"][:10],
                    "title": title,
                    "sentiment": sentiment
                })
        except Exception as e:
            print(f"Error pada {date_str}: {e}")
        current_date += timedelta(days=1)
        time.sleep(0.5)
    df = pd.DataFrame(all_news)
    if not df.empty:
        df['date'] = pd.to_datetime(df['date'])
    return df

print("Mengunduh sentimen berita (mungkin butuh waktu)...")
news_df = get_news_sentiment(START_DATE, END_DATE)
news_df.to_csv(f"{DATA_DIR}/btc_news_raw.csv", index=False)
print(f"Data sentimen mentah: {len(news_df)} berita")
print("Data collection selesai.")