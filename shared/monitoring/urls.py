"""
URL configuration for monitoring endpoints.
"""
from django.urls import path
from . import views

# Note: app_name removed to allow multiple includes with different base paths
# If namespace is needed, use explicit namespace in include() calls

urlpatterns = [
    path("", views.metrics_view, name="prometheus_metrics"),
    path("healthz/", views.healthz_view, name="healthz"),
    path("readyz/", views.readyz_view, name="readyz"),
]

