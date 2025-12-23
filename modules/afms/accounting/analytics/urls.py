from django.urls import path
from . import views

app_name = "analytics"

urlpatterns = [
    path("facebook/capi/", views.facebook_capi_endpoint, name="facebook_capi"),
    path("ga4/measurement/", views.ga4_measurement_endpoint, name="ga4_measurement"),
    path("dashboard/metrics/", views.dashboard_metrics_endpoint, name="dashboard_metrics"),
]

