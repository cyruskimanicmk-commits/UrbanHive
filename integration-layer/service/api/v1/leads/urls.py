"""
Lead API URLs.
"""
from django.urls import path
from .views import LeadCreateView, LeadDetailView, LeadListView, LeadIngestView

urlpatterns = [
    path("", LeadListView.as_view(), name="lead-list"),
    path("create/", LeadCreateView.as_view(), name="lead-create"),
    path("ingest/", LeadIngestView.as_view(), name="lead-ingest"),
    path("<uuid:lead_id>/", LeadDetailView.as_view(), name="lead-detail"),
]





