"""
URL configuration for monitoring endpoints.
"""
from django.urls import path
from . import views

app_name = "monitoring"

urlpatterns = [
    path("", views.metrics_view, name="prometheus_metrics"),
    path("healthz/", views.healthz_view, name="healthz"),
    path("readyz/", views.readyz_view, name="readyz"),
]

