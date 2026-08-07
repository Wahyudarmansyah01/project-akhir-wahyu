from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('api/predict/', views.predict_api, name='predict_api'),
]