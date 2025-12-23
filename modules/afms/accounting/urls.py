"""
URL configuration for AFMS (Accounting & Financial Management System).
Unified with ecosystem-wide routing.
"""
from django.contrib import admin
from django.urls import path, include

# Import unified ecosystem endpoints
try:
    from shared.core.unified_urls import urlpatterns as ecosystem_urls
except ImportError:
    ecosystem_urls = []

urlpatterns = [
    # Ecosystem-wide endpoints
    path("ecosystem/", include(ecosystem_urls)),
    
    # Admin
    path("admin/", admin.site.urls),
    
    # Finance API
    path("api/v1/finance/", include("accounting.finance.urls")),
    
    # Compliance
    path("api/v1/compliance/", include("accounting.compliance.urls")),
    
    # Consent
    path("api/v1/consent/", include("accounting.consent.urls")),
    
    # Analytics
    path("api/v1/analytics/", include("accounting.analytics.urls")),
    
    # Health check / monitoring
    path("healthz/", include("shared.monitoring.urls")),
    path("metrics/", include("shared.monitoring.urls")),
    path("readyz/", include("shared.monitoring.urls")),
]







