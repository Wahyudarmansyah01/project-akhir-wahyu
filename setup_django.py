import os
import shutil
import subprocess
import sys

# ---------- Konfigurasi ----------
PROJECT_NAME = "webapp"
APP_NAME = "predictor"
PARENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.join(PARENT_DIR, PROJECT_NAME)
APP_DIR = os.path.join(PROJECT_DIR, APP_NAME)

# ---------- 1. Hapus project lama jika ada ----------
if os.path.exists(PROJECT_DIR):
    print("Menghapus project Django lama...")
    shutil.rmtree(PROJECT_DIR)

# ---------- 2. Buat project & app Django ----------
print("Membuat project Django baru...")
subprocess.run([sys.executable, "-m", "django", "startproject", PROJECT_NAME], cwd=PARENT_DIR, check=True)
os.chdir(PROJECT_DIR)
subprocess.run([sys.executable, "manage.py", "startapp", APP_NAME], check=True)

# ---------- 3. Tulis ulang file konfigurasi ----------
print("Menulis file konfigurasi...")

# --- settings.py ---
settings_content = '''import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = 'django-insecure-otomatis-setup-key-2024'
DEBUG = True
ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'predictor',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'webapp.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'webapp.wsgi.application'
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True
STATIC_URL = 'static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
'''

with open(os.path.join(PROJECT_DIR, PROJECT_NAME, "settings.py"), "w", encoding='utf-8') as f:
    f.write(settings_content)

# --- project urls.py ---
project_urls_content = '''from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('predictor.urls')),
]
'''
with open(os.path.join(PROJECT_DIR, PROJECT_NAME, "urls.py"), "w", encoding='utf-8') as f:
    f.write(project_urls_content)

# --- predictor/urls.py ---
app_urls_content = '''from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('predict/', views.predict_view, name='predict'),
]
'''
with open(os.path.join(APP_DIR, "urls.py"), "w", encoding='utf-8') as f:
    f.write(app_urls_content)

# --- predictor/views.py (versi dummy) ---
views_content = '''from django.shortcuts import render

def dashboard(request):
    return render(request, 'predictor/dashboard.html')

def predict_view(request):
    # Data dummy – nanti diganti setelah model siap
    context = {
        'prediction': 50000.00,
        'last_price': 49000.00,
        'sentiment': 0.0,
        'error': None
    }
    return render(request, 'predictor/result.html', context)
'''
with open(os.path.join(APP_DIR, "views.py"), "w", encoding='utf-8') as f:
    f.write(views_content)

# ---------- 4. Buat folder & file template ----------
templates_dir = os.path.join(APP_DIR, "templates", "predictor")
os.makedirs(templates_dir, exist_ok=True)

dashboard_html = '''<!DOCTYPE html>
<html>
<head>
    <title>Prediksi Bitcoin</title>
</head>
<body>
    <h1>Prediksi Harga Bitcoin (LSTM + Attention)</h1>
    <p>Klik tombol di bawah untuk melihat prediksi harga besok.</p>
    <a href="{% url 'predict' %}"><button>Prediksi Harga Selanjutnya</button></a>
</body>
</html>
'''
with open(os.path.join(templates_dir, "dashboard.html"), "w", encoding='utf-8') as f:
    f.write(dashboard_html)

result_html = '''<!DOCTYPE html>
<html>
<head>
    <title>Hasil Prediksi</title>
</head>
<body>
    <h1>Hasil Prediksi</h1>
    {% if error %}
        <p style="color:red;">Error: {{ error }}</p>
    {% else %}
        <p>Harga terakhir: <strong>${{ last_price }}</strong></p>
        <p>Sentimen hari ini: {{ sentiment }}</p>
        <p>Prediksi harga besok: <strong>${{ prediction }}</strong></p>
    {% endif %}
    <br>
    <a href="{% url 'dashboard' %}">Kembali ke Dashboard</a>
</body>
</html>
'''
with open(os.path.join(templates_dir, "result.html"), "w", encoding='utf-8') as f:
    f.write(result_html)

# ---------- 5. Verifikasi setup ----------
print("Verifikasi setup Django...")
os.chdir(PROJECT_DIR)
subprocess.run([sys.executable, "manage.py", "check"], check=True)

print("\n✅ Setup Django selesai!")
print(f"Folder project: {PROJECT_DIR}")
print("Untuk menjalankan server:")
print(f"  cd {PROJECT_NAME}")
print("  python manage.py runserver")