from rest_framework.routers import DefaultRouter
from .views import ProjectViewSet, ParcelViewSet, SiteVisitViewSet


router = DefaultRouter()
router.register(r"projects", ProjectViewSet, basename="project")
router.register(r"parcels", ParcelViewSet, basename="parcel")
router.register(r"site-visits", SiteVisitViewSet, basename="sitevisit")


urlpatterns = router.urls


