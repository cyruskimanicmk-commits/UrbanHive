"""
URL configuration for integration layer.
Unified with ecosystem-wide routing.
"""
from django.contrib import admin
from django.urls import path, include
from rest_framework.documentation import include_docs_urls

# Import unified ecosystem endpoints
try:
    from shared.core.unified_urls import urlpatterns as ecosystem_urls
except ImportError:
    ecosystem_urls = []

urlpatterns = [
    # Ecosystem-wide endpoints
    path("ecosystem/", include(ecosystem_urls)),
    
    # Integration Layer specific
    path("admin/", admin.site.urls),
    path("api/v1/", include("api.v1.urls")),
    path("api/v1/webhooks/", include("api.webhooks.urls")),
    path("api/v1/productivity/", include("employee_productivity.urls")),
    path("api/docs/", include_docs_urls(title="Integration Layer API")),
    # Health check endpoints (multiple paths for compatibility)
    path("healthz/", include("api.health.urls")),
    path("api/v1/healthz/", include("api.health.urls")),
]





