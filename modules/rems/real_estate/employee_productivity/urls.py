from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TelemetryViewSet, AdminConsoleViewSet, ApprovalViewSet, ReportViewSet

router = DefaultRouter()
router.register(r'telemetry', TelemetryViewSet, basename='telemetry')
router.register(r'admin-console', AdminConsoleViewSet, basename='admin-console')
router.register(r'approvals', ApprovalViewSet, basename='approvals')
router.register(r'reports', ReportViewSet, basename='reports')

urlpatterns = [
    path('', include(router.urls)),
]
