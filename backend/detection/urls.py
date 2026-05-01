"""Detection app URL patterns."""

from django.urls import path

from . import views

urlpatterns = [
    # Auth
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("session/", views.session_status, name="session-status"),
    path("auth/login/", views.login_view, name="login-legacy"),

    # Core API
    path("upload/", views.upload_logs, name="upload"),
    path("detect/", views.detect_anomalies, name="detect"),
    path("results/", views.get_results, name="results"),
    path("stats/", views.get_stats, name="stats"),

    # Blockchain
    path("blockchain/", views.get_blockchain_logs, name="blockchain"),
    path("blockchain/verify/", views.blockchain_verify, name="blockchain-verify"),
    path("blockchain/status/", views.blockchain_status, name="blockchain-status"),
]
