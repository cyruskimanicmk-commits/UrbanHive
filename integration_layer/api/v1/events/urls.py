"""
Event API URLs.
"""
from django.urls import path
from .views import EventTrackView

urlpatterns = [
    path("track/", EventTrackView.as_view(), name="event-track"),
]


