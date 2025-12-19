"""
URL configuration for marketing_site project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include
from graphene_django.views import GraphQLView
from django.views.decorators.csrf import csrf_exempt
from graphql_schema.schema import schema
from rest_framework.schemas import get_schema_view
from django.views.generic import TemplateView
from properties.webhook_views import parcel_status_changed
from sales.views import payments_webhook

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/consent/", include("consent.urls")),
    path("api/webhooks/", include("leads.webhook_urls")),
    path("api/", include("leads.api_urls")),
    path("api/", include("analytics.urls")),
    path("api/", include("properties.urls")),
    path("api/", include("sales.urls")),
    path("api/ab-testing/", include("ab_testing.urls")),
    path("api/v1/ai/", include("ai_integration.urls")),  # AI integration endpoints
    path("api/v1/", include("core.urls")),  # Core business logic endpoints
    path("compliance/", include("compliance.urls")),  # Compliance and governance management
    path("graphql/", csrf_exempt(GraphQLView.as_view(graphiql=True, schema=schema))),
    path("metrics/", include("monitoring.urls")),
    path("healthz/", include("monitoring.urls")),
    path("readyz/", include("monitoring.urls")),
    # OpenAPI schema for shared contracts
    path("api/schema", get_schema_view(title="Marketing Site API", version="1.0.0", public=True), name="openapi-schema"),
    path("api/docs", TemplateView.as_view(template_name="redoc.html", extra_context={"schema_url": "openapi-schema"}), name="api-docs"),
    # Top-level webhooks
    path("webhooks/parcel_status_changed", csrf_exempt(parcel_status_changed)),
    path("webhooks/payment_confirmed", csrf_exempt(payments_webhook)),
]
