from rest_framework.routers import DefaultRouter
from .views import ProjectViewSet, ParcelViewSet, PlotViewSet


router = DefaultRouter()
router.register(r"projects", ProjectViewSet, basename="project")
router.register(r"parcels", ParcelViewSet, basename="parcel")
router.register(r"plots", PlotViewSet, basename="plot")


urlpatterns = router.urls


