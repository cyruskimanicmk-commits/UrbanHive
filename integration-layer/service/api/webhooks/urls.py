"""
Webhook URL configuration.
"""
from django.urls import path
from .views import ZohoWebhookView, HubSpotWebhookView

urlpatterns = [
    path("zoho/", ZohoWebhookView.as_view(), name="webhook-zoho"),
    path("hubspot/", HubSpotWebhookView.as_view(), name="webhook-hubspot"),
]

