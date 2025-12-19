"""
Lead API URLs.
"""
from django.urls import path
from .views import LeadCreateView, LeadDetailView, LeadListView

urlpatterns = [
    path("", LeadListView.as_view(), name="lead-list"),
    path("create/", LeadCreateView.as_view(), name="lead-create"),
    path("<uuid:lead_id>/", LeadDetailView.as_view(), name="lead-detail"),
]


