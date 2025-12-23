"""
URL configuration for REMS (Real Estate Management System).
Unified with ecosystem-wide routing.
"""
from django.contrib import admin
from django.urls import include, path

try:
    from shared.core.unified_urls import urlpatterns as ecosystem_urls
except ImportError:  # pragma: no cover - ecosystem URLs optional
    ecosystem_urls = []


urlpatterns = [
    # Ecosystem-wide endpoints
    path("ecosystem/", include(ecosystem_urls)),

    # Admin
    path("admin/", admin.site.urls),

    # Core business logic
    path("", include("modules.rems.core.urls")),

    # Real estate module APIs
    path("api/v1/", include("real_estate.listings.urls")),
    path("api/v1/", include("real_estate.leads.api_urls")),
    path("api/v1/", include("real_estate.sales.urls")),
]

# Conditionally include optional modules
try:
    from real_estate.properties import urls as properties_urls
    urlpatterns.append(path("api/v1/", include("real_estate.properties.urls")))
except ImportError:
    pass

try:
    from real_estate.dashboard import urls as dashboard_urls
    urlpatterns.append(path("api/v1/", include("real_estate.dashboard.urls")))
except ImportError:
    pass

try:
    from real_estate.marketing import urls as marketing_urls
    urlpatterns.append(path("api/v1/", include("real_estate.marketing.urls")))
except ImportError:
    pass

try:
    from real_estate.ab_testing import urls as ab_testing_urls
    urlpatterns.append(path("api/v1/", include("real_estate.ab_testing.urls")))
except ImportError:
    pass

try:
    from real_estate.employee_productivity import urls as employee_productivity_urls
    urlpatterns.append(path("api/v1/", include("real_estate.employee_productivity.urls")))
except ImportError:
    pass

# Webhooks
try:
    from real_estate.leads import webhook_urls
    urlpatterns.append(path("api/v1/webhooks/", include("real_estate.leads.webhook_urls")))
except ImportError:
    pass

urlpatterns += [

    # Health check / monitoring
    path("healthz/", include("shared.monitoring.urls")),
]


