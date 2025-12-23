from django.urls import path
from . import webhook_views

app_name = "webhooks"

urlpatterns = [
    path("hubspot/", webhook_views.hubspot_webhook, name="hubspot_webhook"),
]

