"""
API v1 URL configuration.
Includes unified gateway routing.
"""
from django.urls import path, include

# Import gateway with fallback handling
try:
    from api.gateway import unified_gateway_view
    GATEWAY_AVAILABLE = True
except ImportError:
    try:
        from integration_layer.service.api.gateway import unified_gateway_view
        GATEWAY_AVAILABLE = True
    except ImportError:
        GATEWAY_AVAILABLE = False
        def unified_gateway_view(request):
            from django.http import JsonResponse
            return JsonResponse({"error": "Gateway not available"}, status=503)

urlpatterns = [
    # Integration Layer specific routes (must come before gateway)
    
    # Integration Layer specific routes
    path("events/", include("api.v1.events.urls")),
    path("sync/", include("api.v1.sync.urls")),
    path("social/", include("api.v1.social.urls")),
    path("analytics/", include("api.v1.analytics.urls")),
    path("auth/", include("api.v1.auth.urls")),
    path("iam/", include("api.v1.iam.urls")),
    path("google/", include("api.v1.google_workspace.urls")),
    path("microsoft365/", include("api.v1.microsoft_365.urls")),
    path("governance/", include("api.v1.governance.urls")),
    path("marketing/", include("api.v1.marketing.urls")),
    path("canonical/", include("api.v1.canonical.urls")),
    path("oauth/", include("api.v1.oauth.urls")),  # Ad account OAuth connections
    
    # Unified gateway (catches all unmatched routes - must be last)
    # Only add if gateway is available
]

if GATEWAY_AVAILABLE:
    urlpatterns.append(path("<path:path>", unified_gateway_view, name="unified_gateway"))

