"""
API v1 URL configuration.
"""
from django.urls import path, include

urlpatterns = [
    path("leads/", include("api.v1.leads.urls")),
    path("events/", include("api.v1.events.urls")),
    path("sync/", include("api.v1.sync.urls")),
    path("social/", include("api.v1.social.urls")),
    path("analytics/", include("api.v1.analytics.urls")),
    path("auth/", include("api.v1.auth.urls")),
    path("google/", include("api.v1.google_workspace.urls")),
    path("microsoft365/", include("api.v1.microsoft_365.urls")),
]

