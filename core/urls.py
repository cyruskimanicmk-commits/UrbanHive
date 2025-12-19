"""
URL configuration for core business logic API.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    PartyViewSet, LeadProfileViewSet, CustomerProfileViewSet,
    ProjectViewSet, ParcelViewSet, PlotViewSet,
    ApprovalRequestViewSet,
    ReservationViewSet, QuoteViewSet,
    ReceiptViewSet, PaymentScheduleItemViewSet, RefundViewSet,
    PipelineInstanceViewSet,
)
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
    path("api/v1/hr/", include("core.urls_hr_compliance")),
]

