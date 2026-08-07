Berikut adalah **command line** untuk menjalankan proyek ini dari awal:

---

### 1. Buka terminal di dalam folder proyek (tempat `manage.py` berada)

```bash
cd E:\python 2026\bitcoin_predictor\webapp   # sesuaikan dengan path Anda
```

---

### 2. (Opsional) Buat dan aktifkan virtual environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux / Mac:**
```bash
python3 -m venv venv
source venv/bin/activate
```

---

### 3. Install semua dependensi yang diperlukan

```bash
pip install django tensorflow joblib yfinance textblob requests
```

> Jika ingin versi spesifik, gunakan:
> ```bash
> pip install django==4.2 tensorflow==2.15.0 joblib==1.4.2 yfinance==0.2.28 textblob==0.17.1 requests==2.31.0
> ```

---

### 4. Pastikan file model & scaler sudah ada di folder `models/`

Cek apakah file berikut ada di `E:\python 2026\bitcoin_predictor\webapp\models\`:
- `btc_lstm_attention.keras`
- `scaler_price.pkl`
- `scaler_sentiment.pkl`

Jika belum, letakkan di sana.

---

### 5. Jalankan server Django

```bash
python manage.py runserver
```

---

### 6. Buka browser dan akses

```
http://127.0.0.1:8000/
```

---

### Troubleshooting jika ada error

- **Error "No module named 'predictor'"** → pastikan `predictor` ada di `INSTALLED_APPS` di `settings.py`.
- **Error model tidak ditemukan** → periksa kembali path di `views.py`, pastikan `BASE_DIR` mengarah ke folder yang benar.
- **Error TensorFlow atau Keras** → coba install ulang TensorFlow dengan versi yang sesuai dengan model Anda.

---

Jika masih ada kendala, silakan copy paste pesan error yang muncul di terminal, saya akan bantu perbaiki. 🚀