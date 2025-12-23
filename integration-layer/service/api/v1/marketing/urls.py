"""URLs for Marketing API."""

from rest_framework.routers import DefaultRouter
from django.urls import path, include

from . import views

# Create router for ViewSets
router = DefaultRouter()
router.register(r'jobs', views.MarketingJobViewSet, basename='marketing-job')
router.register(r'assets', views.MarketingAssetViewSet, basename='marketing-asset')
router.register(r'tokens', views.MetaTokenViewSet, basename='meta-token')

# Additional URL patterns
urlpatterns = [
    path('', include(router.urls)),
    path('insights/', views.MarketingInsightsViewSet.as_view({'get': 'pull_insights'}), name='insights-pull'),
    path('conversions/upload/', views.MarketingConversionsViewSet.as_view({'post': 'upload_conversions'}), name='conversions-upload'),
    path('conversions/status/', views.MarketingConversionsViewSet.as_view({'get': 'upload_status'}), name='conversions-status'),
]
