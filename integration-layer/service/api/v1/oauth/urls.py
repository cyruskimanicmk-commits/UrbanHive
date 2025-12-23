"""
URL routing for OAuth ad account connections.
"""
from django.urls import path
from .views import (
    MetaOAuthInitiateView,
    MetaOAuthCallbackView,
    GoogleAdsOAuthInitiateView,
    GoogleAdsOAuthCallbackView,
    OAuthConnectionListView,
    OAuthConnectionDisconnectView,
    OAuthConnectionRefreshView,
)

urlpatterns = [
    # Meta (Facebook/Instagram) OAuth
    path('meta/initiate/', MetaOAuthInitiateView.as_view(), name='meta-oauth-initiate'),
    path('meta/callback/', MetaOAuthCallbackView.as_view(), name='meta-oauth-callback'),
    
    # Google Ads OAuth
    path('google/initiate/', GoogleAdsOAuthInitiateView.as_view(), name='google-oauth-initiate'),
    path('google/callback/', GoogleAdsOAuthCallbackView.as_view(), name='google-oauth-callback'),
    
    # Connection Management
    path('connections/', OAuthConnectionListView.as_view(), name='oauth-connection-list'),
    path('connections/<uuid:connection_id>/disconnect/', OAuthConnectionDisconnectView.as_view(), name='oauth-connection-disconnect'),
    path('connections/<uuid:connection_id>/refresh/', OAuthConnectionRefreshView.as_view(), name='oauth-connection-refresh'),
]









