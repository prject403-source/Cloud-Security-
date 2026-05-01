"""
Detection App URL Patterns
"""
from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('auth/login/', views.login_view, name='login'),

    # Core API
    path('upload/', views.upload_logs, name='upload'),
    path('detect/', views.detect_anomalies, name='detect'),
    path('results/', views.get_results, name='results'),
    path('blockchain/', views.get_blockchain_logs, name='blockchain'),
    path('stats/', views.get_stats, name='stats'),
]
