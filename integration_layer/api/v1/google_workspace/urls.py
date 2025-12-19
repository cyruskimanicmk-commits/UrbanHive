"""
URL routing for Google Workspace API.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import GoogleWorkspaceViewSet
from .auth_views import initiate_oauth, oauth_callback, check_connection, disconnect

router = DefaultRouter()
router.register(r'workspace', GoogleWorkspaceViewSet, basename='google-workspace')

urlpatterns = [
    path('', include(router.urls)),
    path('oauth/initiate/', initiate_oauth, name='google-workspace-oauth-initiate'),
    path('oauth/callback/', oauth_callback, name='google-workspace-oauth-callback'),
    path('oauth/check/', check_connection, name='google-workspace-oauth-check'),
    path('oauth/disconnect/', disconnect, name='google-workspace-oauth-disconnect'),
]

