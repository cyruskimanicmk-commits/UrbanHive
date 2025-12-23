"""
API URL patterns for Lead endpoints.
"""
from django.urls import path
from . import views

app_name = "leads_api"

urlpatterns = [
    path("leads/", views.lead_list_create_view, name="lead-list-create"),
    path("leads/<int:pk>/", views.lead_detail_view, name="lead-detail"),
]

