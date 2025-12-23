"""
URL configuration for marketing_site project.
"""

from django.contrib import admin
from django.urls import path, include
from graphene_django.views import GraphQLView
from django.views.decorators.csrf import csrf_exempt
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)
from rest_framework.schemas import get_schema_view
from django.views.generic import TemplateView

# Import unified ecosystem endpoints
try:
    from shared.core.unified_urls import urlpatterns as ecosystem_urls
except ImportError:
    ecosystem_urls = []

# Import webhook views with fallback handling
try:
    from real_estate.properties.webhook_views import parcel_status_changed
except ImportError:
    try:
        from properties.webhook_views import parcel_status_changed
    except ImportError:
        def parcel_status_changed(request):
            from django.http import JsonResponse
            return JsonResponse({"error": "Webhook handler not available"}, status=503)

try:
    from real_estate.sales.views import payments_webhook
except ImportError:
    try:
        from sales.views import payments_webhook
    except ImportError:
        def payments_webhook(request):
            from django.http import JsonResponse
            return JsonResponse({"error": "Webhook handler not available"}, status=503)

# Import GraphQL schema
try:
    from graphql_schema.schema import schema
except ImportError:
    schema = None

# API URL Configuration - build dynamically to handle missing modules
api_patterns = [
    # Authentication
    path('auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    path('auth/', include('accounts.urls')),
]

# Conditionally include module-specific URLs
# Listings API
try:
    api_patterns.append(path('listings/', include('real_estate.listings.urls')))
except:
    try:
        api_patterns.append(path('listings/', include('listings.urls')))
    except:
        pass

# Consent
try:
    api_patterns.append(path('consent/', include('accounting.consent.urls')))
except:
    try:
        api_patterns.append(path('consent/', include('consent.urls')))
    except:
        pass

# Analytics
try:
    api_patterns.append(path('analytics/', include('accounting.analytics.urls')))
except:
    try:
        api_patterns.append(path('analytics/', include('analytics.urls')))
    except:
        pass

# Leads
try:
    api_patterns.append(path('leads/', include('real_estate.leads.api_urls')))
except:
    try:
        api_patterns.append(path('leads/', include('leads.api_urls')))
    except:
        pass

# Properties
try:
    api_patterns.append(path('properties/', include('real_estate.properties.urls')))
except:
    try:
        api_patterns.append(path('properties/', include('properties.urls')))
    except:
        pass

# Sales
try:
    api_patterns.append(path('sales/', include('real_estate.sales.urls')))
except:
    try:
        api_patterns.append(path('sales/', include('sales.urls')))
    except:
        pass

# A/B Testing
try:
    api_patterns.append(path('ab-testing/', include('real_estate.ab_testing.urls')))
except:
    try:
        api_patterns.append(path('ab-testing/', include('ab_testing.urls')))
    except:
        pass

# AI Integration
try:
    api_patterns.append(path('ai/', include('shared.ai_integration.urls')))
except:
    try:
        api_patterns.append(path('ai/', include('ai_integration.urls')))
    except:
        pass

# Core business logic
try:
    api_patterns.append(path('', include('core.urls')))
except:
    pass

# Build main urlpatterns
urlpatterns = [
    # Ecosystem-wide endpoints
    path('ecosystem/', include(ecosystem_urls)),
    
    # Admin
    path('admin/', admin.site.urls),
    
    # API v1
    path('api/v1/', include(api_patterns)),
    
    # GraphQL
    path('graphql/', csrf_exempt(GraphQLView.as_view(graphiql=True, schema=schema))) if schema else None,
    
    # Monitoring endpoints
    # Note: Each path maps to a specific view in monitoring.urls
    # metrics/ -> metrics_view (path "" in monitoring.urls)
    # healthz/ -> healthz_view (path "healthz/" in monitoring.urls)  
    # readyz/ -> readyz_view (path "readyz/" in monitoring.urls)
    path('metrics/', include('shared.monitoring.urls')),
    path('healthz/', include('shared.monitoring.urls')),
    path('readyz/', include('shared.monitoring.urls')),
    
    # API Documentation
    path('api/schema', get_schema_view(
        title="UrbanHive API", 
        description="API for UrbanHive Real Estate Management System",
        version="1.0.0",
        public=True
    ), name="openapi-schema"),
    
    path('api/docs/', TemplateView.as_view(
        template_name="redoc.html",
        extra_context={"schema_url": "openapi-schema"}
    ), name="api-docs"),
    
    # Webhooks
    path('webhooks/parcel_status_changed', csrf_exempt(parcel_status_changed)),
    path('webhooks/payment_confirmed', csrf_exempt(payments_webhook)),
]

# Add compliance routes conditionally
try:
    urlpatterns.append(path('compliance/', include('accounting.compliance.urls')))
except:
    try:
        urlpatterns.append(path('compliance/', include('compliance.urls')))
    except:
        pass

# Filter out None values
urlpatterns = [p for p in urlpatterns if p is not None]
