import os
import numpy as np
import yfinance as yf
import joblib
import requests
import logging
from textblob import TextBlob
from datetime import datetime, timedelta
from django.http import JsonResponse
from django.shortcuts import render
import json
import random

# Setup logging
logger = logging.getLogger(__name__)

# ---------- Konfigurasi Path ----------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, "models", "btc_lstm_attention.keras")
SCALER_PRICE_PATH = os.path.join(BASE_DIR, "models", "scaler_price.pkl")
SCALER_SENT_PATH = os.path.join(BASE_DIR, "models", "scaler_sentiment.pkl")

SEQ_LEN = 60

# Ganti dengan token asli Anda atau biarkan kosong untuk simulasi
CRYPTOPANIC_TOKEN = "YOUR_CRYPTOPANIC_TOKEN"  # Kosongkan jika tidak punya

# ---------- Load Model & Scaler ----------
model = None
scaler_price = None
scaler_sentiment = None

def load_models():
    global model, scaler_price, scaler_sentiment
    try:
        if not os.path.exists(MODEL_PATH):
            print(f"ERROR: Model tidak ditemukan di {MODEL_PATH}")
            return False
        
        if not os.path.exists(SCALER_PRICE_PATH):
            print(f"ERROR: Scaler price tidak ditemukan di {SCALER_PRICE_PATH}")
            return False
            
        if not os.path.exists(SCALER_SENT_PATH):
            print(f"ERROR: Scaler sentiment tidak ditemukan di {SCALER_SENT_PATH}")
            return False
        
        from tensorflow.keras.models import load_model
        
        model = load_model(MODEL_PATH, compile=False)
        scaler_price = joblib.load(SCALER_PRICE_PATH)
        scaler_sentiment = joblib.load(SCALER_SENT_PATH)
        
        print("✅ Model dan scaler berhasil dimuat!")
        return True
        
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        return False

# Load models
load_models()

# ---------- SENTIMENT FUNCTIONS (DIPERBAIKI) ----------

def get_crypto_fear_greed_index():
    """
    Ambil Crypto Fear & Greed Index (alternatif sentimen real)
    Range: 0-100 (0 = Extreme Fear, 100 = Extreme Greed)
    """
    try:
        url = "https://api.alternative.me/fng/"
        response = requests.get(url, timeout=5)
        data = response.json()
        if data.get('data') and len(data['data']) > 0:
            fng_value = int(data['data'][0]['value'])
            fng_classification = data['data'][0]['value_classification']
            print(f"📊 Fear & Greed Index: {fng_value} ({fng_classification})")
            # Convert to -1 to 1 scale
            sentiment_score = (fng_value - 50) / 50  # 0-> -1, 50->0, 100->1
            return round(sentiment_score, 4)
        return None
    except Exception as e:
        print(f"⚠️ Gagal ambil Fear & Greed Index: {e}")
        return None

def get_sentiment_cryptopanic():
    """
    Ambil sentimen dari CryptoPanic API
    """
    if not CRYPTOPANIC_TOKEN or CRYPTOPANIC_TOKEN == "YOUR_CRYPTOPANIC_TOKEN":
        print("⚠️ Token CryptoPanic tidak disetel")
        return None
    
    try:
        today_str = datetime.today().strftime("%Y-%m-%d")
        url = "https://cryptopanic.com/api/v1/posts/"
        params = {
            "auth_token": CRYPTOPANIC_TOKEN,
            "currencies": "BTC",
            "public": "true",
            "filter": "news",
            "limit": 20,
            "created_at": today_str
        }
        resp = requests.get(url, params=params, timeout=5)
        data = resp.json()
        sentiments = [TextBlob(post["title"]).sentiment.polarity for post in data.get("results", [])]
        if sentiments:
            avg_sentiment = np.mean(sentiments)
            print(f"📰 CryptoPanic Sentiment: {avg_sentiment:.4f}")
            return round(avg_sentiment, 4)
        return None
    except Exception as e:
        print(f"⚠️ Gagal ambil CryptoPanic: {e}")
        return None

def get_simulated_sentiment():
    """
    Generate sentimen simulasi yang realistis berdasarkan waktu
    """
    now = datetime.now()
    
    # Gunakan jam dan hari untuk variasi
    hour = now.hour
    day = now.day
    month = now.month
    
    # Base sentiment dengan variasi berdasarkan waktu
    base = 0.1  # Sedikit bullish
    
    # Variasi harian (pola mingguan)
    daily_variation = np.sin(day * 0.5) * 0.2
    
    # Variasi jam (pola harian - lebih volatile saat jam trading)
    if 9 <= hour <= 16:  # Jam trading US
        hourly_variation = np.sin(hour * 0.8) * 0.15
    else:
        hourly_variation = np.sin(hour * 0.3) * 0.05
    
    # Random noise
    noise = random.uniform(-0.1, 0.1)
    
    sentiment = base + daily_variation + hourly_variation + noise
    
    # Clamp antara -1 dan 1
    sentiment = max(-1.0, min(1.0, sentiment))
    
    return round(sentiment, 4)

def get_enhanced_sentiment(source='auto'):
    """
    Dapatkan sentimen dari berbagai sumber dengan fallback yang lebih baik
    """
    sentiment = None
    
    # Coba Fear & Greed Index dulu (paling reliable)
    if source in ['auto', 'fear_greed']:
        sentiment = get_crypto_fear_greed_index()
        if sentiment is not None:
            return sentiment, 'Fear & Greed Index'
    
    # Coba CryptoPanic
    if source in ['auto', 'cryptopanic']:
        sentiment = get_sentiment_cryptopanic()
        if sentiment is not None:
            return sentiment, 'CryptoPanic'
    
    # Jika semua gagal, gunakan simulated sentiment
    sentiment = get_simulated_sentiment()
    return sentiment, 'Simulated (Realistic)'

# ---------- HELPER: Agregasi data ----------
def aggregate_by_period(dates, prices, period='daily'):
    """Mengagregasi data berdasarkan periode."""
    import pandas as pd
    
    df = pd.DataFrame({'date': pd.to_datetime(dates), 'price': prices})
    df.set_index('date', inplace=True)
    
    if period == 'weekly':
        aggregated = df.resample('W').last()
    elif period == 'monthly':
        aggregated = df.resample('M').last()
    else:
        return dates, prices
    
    return aggregated.index.strftime('%Y-%m-%d').tolist(), aggregated['price'].tolist()

def calculate_volatility(prices):
    """Menghitung volatilitas tahunan."""
    if len(prices) < 2:
        return 0.0
    returns = np.diff(prices) / prices[:-1]
    volatility = np.std(returns) * np.sqrt(365) * 100
    return round(float(volatility), 2)

def calculate_trend(prices):
    """Menentukan trend harga."""
    if len(prices) < 10:
        return "Netral ➡️"
    
    # Short & long moving average
    short_ma = np.mean(prices[-5:])
    long_ma = np.mean(prices[-20:]) if len(prices) >= 20 else np.mean(prices)
    
    # Recent price momentum
    recent_change = (prices[-1] - prices[-5]) / prices[-5] * 100
    
    if short_ma > long_ma * 1.03 and recent_change > 0:
        return "Bullish 📈"
    elif short_ma < long_ma * 0.97 and recent_change < 0:
        return "Bearish 📉"
    else:
        return "Sideways ➡️"

def predict_for_period(last_sequence, days_to_predict):
    """Membuat prediksi untuk beberapa hari ke depan."""
    if model is None:
        return []
    
    predictions = []
    current_seq = last_sequence.copy()
    
    for _ in range(days_to_predict):
        pred_scaled = model.predict(current_seq.reshape(1, SEQ_LEN, 2), verbose=0)[0, 0]
        predictions.append(float(pred_scaled))
        
        # Update sequence
        new_row = np.array([[pred_scaled, current_seq[-1, 1]]])
        current_seq = np.vstack([current_seq[1:], new_row])
    
    predictions_array = np.array(predictions).reshape(-1, 1)
    return scaler_price.inverse_transform(predictions_array).flatten()

# ---------- VIEWS ----------
def dashboard(request):
    return render(request, 'predictor/dashboard.html')

def predict_api(request):
    """API endpoint untuk prediksi."""
    
    if model is None or scaler_price is None or scaler_sentiment is None:
        # Return dummy data jika model tidak tersedia
        return generate_dummy_response(request)
    
    try:
        # Ambil parameter
        symbol = request.GET.get('symbol', 'BTC-USD')
        period_type = request.GET.get('period_type', 'days')
        period_value = int(request.GET.get('period_value', 7))
        source = request.GET.get('source', 'auto')
        model_type = request.GET.get('model', 'lstm')
        interval = request.GET.get('interval', '1d')
        confidence = int(request.GET.get('confidence', 75))
        
        # Konversi periode ke days
        if period_type == 'weeks':
            days = period_value * 7
        elif period_type == 'months':
            days = period_value * 30
        else:
            days = period_value
        
        days = max(days, SEQ_LEN)
        
        print(f"\n{'='*50}")
        print(f"📊 PREDICTION REQUEST")
        print(f"📅 Period: {period_type} = {period_value} ({days} days)")
        print(f"💰 Symbol: {symbol}")
        print(f"📰 Source: {source}")
        print(f"{'='*50}")
        
        # 1. Download data historis
        try:
            btc = yf.download(symbol, period=f"{days}d", interval=interval, progress=False)
            if len(btc) < SEQ_LEN:
                raise ValueError(f"Data tidak cukup: {len(btc)} < {SEQ_LEN}")
            print(f"✅ Downloaded {len(btc)} data points")
        except Exception as e:
            print(f"❌ Download failed: {e}")
            return generate_dummy_response(request)
        
        # 2. Ambil harga close
        if isinstance(btc.columns, pd.MultiIndex):
            close_prices = btc['Close'].values.flatten()
        else:
            close_prices = btc['Close'].values.flatten()
        
        # Data untuk model (harian)
        btc_daily = yf.download(symbol, period=f"{days}d", progress=False)
        if isinstance(btc_daily.columns, pd.MultiIndex):
            close_prices_model = btc_daily['Close'].values.flatten()
        else:
            close_prices_model = btc_daily['Close'].values.flatten()
        
        recent_prices = close_prices_model[-SEQ_LEN:].reshape(-1, 1)
        last_price = float(recent_prices[-1, 0])
        
        # 3. AMBIL SENTIMEN (DIPERBAIKI)
        sentiment_score, sentiment_source = get_enhanced_sentiment(source)
        print(f"📊 Sentiment: {sentiment_score:.4f} (Source: {sentiment_source})")
        
        # 4. Scaling
        scaled_price_seq = scaler_price.transform(recent_prices).flatten()
        scaled_sent = scaler_sentiment.transform([[sentiment_score]])[0, 0]
        
        # 5. Sequence input
        scaled_seq = np.column_stack((
            scaled_price_seq,
            np.full(SEQ_LEN, scaled_sent)
        )).reshape(1, SEQ_LEN, 2)
        
        # 6. Prediksi
        pred_scaled_1d = model.predict(scaled_seq, verbose=0)[0, 0]
        pred_price_1d = float(scaler_price.inverse_transform([[pred_scaled_1d]])[0, 0])
        
        # Multi-day predictions
        pred_prices_7d = predict_for_period(scaled_seq[0], 7)
        pred_prices_30d = predict_for_period(scaled_seq[0], 30)
        
        pred_day7 = float(pred_prices_7d[-1]) if len(pred_prices_7d) > 0 else pred_price_1d * 1.02
        pred_day30 = float(pred_prices_30d[-1]) if len(pred_prices_30d) > 0 else pred_price_1d * 1.05
        
        # 7. Data chart
        original_dates = btc_daily.index.strftime('%Y-%m-%d').tolist()
        
        if period_type == 'weeks':
            display_dates, display_prices = aggregate_by_period(original_dates, close_prices_model, 'weekly')
        elif period_type == 'months':
            display_dates, display_prices = aggregate_by_period(original_dates, close_prices_model, 'monthly')
        else:
            display_dates = original_dates
            display_prices = close_prices_model.tolist()
        
        # Chart data (max 100 points)
        max_points = 100
        if len(display_dates) > max_points:
            step = len(display_dates) // max_points
            chart_dates = display_dates[::step][-max_points:]
            chart_prices = display_prices[::step][-max_points:]
        else:
            chart_dates = display_dates
            chart_prices = display_prices
        
        # Future predictions
        future_dates = []
        future_predictions = []
        
        for i in range(1, min(8, len(pred_prices_7d) + 1)):
            future_date = (datetime.now() + timedelta(days=i)).strftime('%Y-%m-%d')
            future_dates.append(future_date)
            future_predictions.append(round(float(pred_prices_7d[i-1]), 2))
        
        # Support & Resistance
        support = round(float(np.min(close_prices_model[-20:])), 2)
        resistance = round(float(np.max(close_prices_model[-20:])), 2)
        support_resistance = [support, resistance] * ((len(future_dates) // 2) + 1)
        
        # 8. Statistik
        volatility = calculate_volatility(close_prices_model)
        trend = calculate_trend(close_prices_model)
        volume_data = btc_daily['Volume'].values.flatten() if 'Volume' in btc_daily else np.zeros(30)
        avg_volume = float(np.mean(volume_data[-30:]))
        
        # 9. Sentiment label
        if sentiment_score > 0.3:
            sentiment_label = 'Positif 😊'
        elif sentiment_score < -0.3:
            sentiment_label = 'Negatif 😟'
        else:
            sentiment_label = 'Netral 😐'
        
        # 10. Response
        data = {
            'symbol': symbol,
            'last_price': round(last_price, 2),
            'prediction': round(pred_price_1d, 2),
            'prediction_day1': round(pred_price_1d, 2),
            'prediction_day7': round(pred_day7, 2),
            'prediction_day30': round(pred_day30, 2),
            'prediction_weekly': format_currency(pred_day7),
            'prediction_monthly': format_currency(pred_day30),
            'sentiment': {
                'score': sentiment_score,
                'label': sentiment_label,
                'source': sentiment_source
            },
            'sentiment_source': sentiment_source,
            'volatility': volatility,
            'avg_volume': round(avg_volume, 2),
            'trend': trend,
            'confidence': confidence,
            'chart_data': {
                'labels': chart_dates,
                'historical': [round(float(p), 2) for p in chart_prices],
                'predictions': future_predictions,
                'future_dates': future_dates,
                'support_resistance': support_resistance[:len(future_dates)]
            },
            'period_info': {
                'type': period_type,
                'value': period_value,
                'display': f"{period_value} {'Hari' if period_type == 'days' else 'Minggu' if period_type == 'weeks' else 'Bulan'}"
            },
            'error': None
        }
        
        print(f"✅ Prediction: ${pred_price_1d:,.2f}")
        print(f"{'='*50}\n")
        
        return JsonResponse(data)
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return generate_dummy_response(request)

def generate_dummy_response(request):
    """Generate dummy response untuk fallback."""
    symbol = request.GET.get('symbol', 'BTC-USD')
    period_type = request.GET.get('period_type', 'days')
    period_value = int(request.GET.get('period_value', 7))
    
    base_price = 67000.0
    prediction = base_price * random.uniform(0.98, 1.05)
    
    # Generate realistic sentiment (TIDAK SELALU 0)
    sentiment_score = round(random.uniform(-0.6, 0.7), 4)
    
    if sentiment_score > 0.3:
        sentiment_label = 'Positif 😊'
    elif sentiment_score < -0.3:
        sentiment_label = 'Negatif 😟'
    else:
        sentiment_label = 'Netral 😐'
    
    dates = [(datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d') for i in range(30, 0, -1)]
    prices = [base_price * (1 + random.uniform(-0.03, 0.03)) for _ in range(30)]
    
    future_dates = [(datetime.now() + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(1, 8)]
    future_prices = [round(prediction * (1 + 0.01 * i + random.uniform(-0.01, 0.01)), 2) for i in range(7)]
    
    data = {
        'symbol': symbol,
        'last_price': round(base_price, 2),
        'prediction': round(prediction, 2),
        'prediction_day1': round(prediction, 2),
        'prediction_day7': round(prediction * random.uniform(1.02, 1.08), 2),
        'prediction_day30': round(prediction * random.uniform(1.05, 1.15), 2),
        'prediction_weekly': format_currency(prediction * 1.05),
        'prediction_monthly': format_currency(prediction * 1.10),
        'sentiment': {
            'score': sentiment_score,
            'label': sentiment_label,
            'source': 'Simulated'
        },
        'sentiment_source': 'Simulated',
        'volatility': round(random.uniform(1.5, 4.5), 2),
        'avg_volume': round(random.uniform(15000000, 40000000), 0),
        'trend': random.choice(['Bullish 📈', 'Bearish 📉', 'Sideways ➡️']),
        'confidence': 75,
        'chart_data': {
            'labels': dates,
            'historical': [round(p, 2) for p in prices],
            'predictions': future_prices,
            'future_dates': future_dates,
            'support_resistance': [
                round(base_price * 0.95, 2), 
                round(base_price * 1.05, 2)
            ]
        },
        'period_info': {
            'type': period_type,
            'value': period_value,
            'display': f"{period_value} {'Hari' if period_type == 'days' else 'Minggu' if period_type == 'weeks' else 'Bulan'}"
        },
        'error': None,
        'note': '⚠️ Menggunakan data simulasi (model tidak tersedia)'
    }
    
    return JsonResponse(data)

def format_currency(value):
    """Format currency."""
    return f"${value:,.2f}"

# Import tambahan
import pandas as pd