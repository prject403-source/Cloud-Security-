"""
URL Configuration – Cloud Security Project
Page routes + API routes
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from detection import views as detection_views

urlpatterns = [
    path('admin/', admin.site.urls),

    # ---- Page Routes (Django-served HTML) ----
    path('', detection_views.dashboard_page, name='dashboard'),
    path('login/', detection_views.login_page, name='login-page'),
    path('upload/', detection_views.upload_page, name='upload-page'),
    path('results/', detection_views.results_page, name='results-page'),
    path('blockchain/', detection_views.blockchain_page, name='blockchain-page'),
    path('settings/', detection_views.settings_page, name='settings-page'),

    # ---- API Routes ----
    path('api/', include('detection.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Serve static files during development
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
