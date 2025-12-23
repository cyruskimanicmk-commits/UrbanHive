"""
URL configuration for core business logic API.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
# Import from views.py (main views file) - need to import from the module file directly
# since we have both views.py (module) and views/ (package)
import sys
import importlib.util
from pathlib import Path

# Import from the views.py module file directly (not the package)
_views_module_path = Path(__file__).parent / "views.py"
spec = importlib.util.spec_from_file_location("core_views", _views_module_path)
core_views = importlib.util.module_from_spec(spec)
# Set package for relative imports
core_views.__package__ = "modules.rems.core"
spec.loader.exec_module(core_views)

# Import viewsets from the module
PartyViewSet = core_views.PartyViewSet
LeadProfileViewSet = core_views.LeadProfileViewSet
CustomerProfileViewSet = core_views.CustomerProfileViewSet
ProjectViewSet = core_views.ProjectViewSet
ParcelViewSet = core_views.ParcelViewSet
PlotViewSet = core_views.PlotViewSet
ApprovalRequestViewSet = core_views.ApprovalRequestViewSet
ReservationViewSet = core_views.ReservationViewSet
QuoteViewSet = core_views.QuoteViewSet
ReceiptViewSet = core_views.ReceiptViewSet
PaymentScheduleItemViewSet = core_views.PaymentScheduleItemViewSet
RefundViewSet = core_views.RefundViewSet
PipelineInstanceViewSet = core_views.PipelineInstanceViewSet

# Import from views package submodules
from .views.title_search import (
    TitleSearchRequestViewSet,
    TitleSearchCaseViewSet,
    TitleSearchAuditEventViewSet,
)
from .views.demand_analytics import DemandAnalyticsViewSet

router = DefaultRouter()
router.register(r"parties", PartyViewSet, basename="party")
router.register(r"lead-profiles", LeadProfileViewSet, basename="lead-profile")
router.register(r"customer-profiles", CustomerProfileViewSet, basename="customer-profile")
router.register(r"projects", ProjectViewSet, basename="project")
router.register(r"parcels", ParcelViewSet, basename="parcel")
router.register(r"plots", PlotViewSet, basename="plot")
router.register(r"approval-requests", ApprovalRequestViewSet, basename="approval-request")
router.register(r"reservations", ReservationViewSet, basename="reservation")
router.register(r"quotes", QuoteViewSet, basename="quote")
router.register(r"receipts", ReceiptViewSet, basename="receipt")
router.register(r"payment-schedule-items", PaymentScheduleItemViewSet, basename="payment-schedule-item")
router.register(r"refunds", RefundViewSet, basename="refund")
router.register(r"pipeline-instances", PipelineInstanceViewSet, basename="pipeline-instance")
router.register(r"title-search", TitleSearchRequestViewSet, basename="title-search")
router.register(r"title-search-cases", TitleSearchCaseViewSet, basename="title-search-case")
router.register(r"title-search-audit", TitleSearchAuditEventViewSet, basename="title-search-audit")
router.register(r"demand-analytics", DemandAnalyticsViewSet, basename="demand-analytics")

app_name = "core"

urlpatterns = [
    path("api/v1/", include(router.urls)),
    path("api/v1/hr/", include("modules.rems.core.urls_hr_compliance")),
]

