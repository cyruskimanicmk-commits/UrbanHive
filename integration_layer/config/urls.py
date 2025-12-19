"""
URL configuration for integration layer.
"""
from django.contrib import admin
from django.urls import path, include
from rest_framework.documentation import include_docs_urls

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("api.v1.urls")),
    path("api/v1/webhooks/", include("api.webhooks.urls")),
    path("api/docs/", include_docs_urls(title="Integration Layer API")),
    path("healthz/", include("api.health.urls")),
]


