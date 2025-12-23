"""
URL configuration for AI integration.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    AIChatViewSet, AIConsentViewSet, AIAuditLogViewSet,
    AIWorkflowViewSet, OfflineAIRequestViewSet, AIConfigurationViewSet
)

router = DefaultRouter()
router.register(r'chat', AIChatViewSet, basename='ai-chat')
router.register(r'consent', AIConsentViewSet, basename='ai-consent')
router.register(r'audit', AIAuditLogViewSet, basename='ai-audit')
router.register(r'workflows', AIWorkflowViewSet, basename='ai-workflow')
router.register(r'offline', OfflineAIRequestViewSet, basename='ai-offline')
router.register(r'config', AIConfigurationViewSet, basename='ai-config')

app_name = 'ai_integration'

urlpatterns = [
    path('', include(router.urls)),
]





