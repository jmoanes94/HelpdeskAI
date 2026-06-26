"""Root URL configuration."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('knowledge.urls')),
    path('accounts/', include('accounts.urls')),
    path('ai/', include('ai_assistant.urls')),
    path('tickets/', include('tickets.urls')),
    path('dashboard/', include('analytics.urls')),
    path('notifications/', include('notifications.urls')),
    path('audit/', include('auditlog.urls')),
    path('api/', include('config.api_urls')),
]

if settings.DEBUG or settings.SERVE_MEDIA:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
