"""
Event API URLs.
"""
from django.urls import path
from .views import EventTrackView, EventGatewayIngestView

urlpatterns = [
    path("track/", EventTrackView.as_view(), name="event-track"),
    path("gateway/", EventGatewayIngestView.as_view(), name="event-gateway"),
]





