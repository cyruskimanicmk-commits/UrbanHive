"""
URL configuration for A/B testing API.
"""
from django.urls import path
from . import views

app_name = "ab_testing"

urlpatterns = [
    path("convert/", views.record_conversion_view, name="record_conversion"),
    path("statistics/<str:test_name>/", views.test_statistics_view, name="test_statistics"),
]

