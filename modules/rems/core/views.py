"""
REST API viewsets for core business logic models.
"""
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django.utils import timezone
from .models import (
    Party, LeadProfile, CustomerProfile, VendorProfile, StaffProfile,
    Project, Parcel, Block, Plot,
    ApprovalRequest, Reservation, Quote,
    Receipt, PaymentScheduleItem, Refund,
    PipelineInstance, SourcingCase, PlotInventory,
)
from .serializers import (
    PartySerializer, LeadProfileSerializer, CustomerProfileSerializer,
    ProjectSerializer, ParcelSerializer, PlotSerializer,
    ApprovalRequestSerializer, ReservationSerializer, QuoteSerializer,
    ReceiptSerializer, PaymentScheduleItemSerializer, RefundSerializer,
    PipelineInstanceSerializer,
)
from .services import (
    ReservationService, ReceiptService, ApprovalService,
    PipelineService, PlotService,
)


# ==================== Party Viewsets ====================

class PartyViewSet(viewsets.ModelViewSet):
    """ViewSet for Party model."""
    queryset = Party.objects.all().order_by("-created_at")
    serializer_class = PartySerializer
    permission_classes = [permissions.IsAuthenticated]
    search_fields = ["email", "phone", "national_id", "first_name", "last_name"]
    filterset_fields = ["email", "phone", "national_id"]


class LeadProfileViewSet(viewsets.ModelViewSet):
    """ViewSet for LeadProfile."""
    queryset = LeadProfile.objects.all().order_by("-created_at")
    serializer_class = LeadProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["source", "status", "consent_status"]


class CustomerProfileViewSet(viewsets.ModelViewSet):
    """ViewSet for CustomerProfile."""
    queryset = CustomerProfile.objects.all().order_by("-created_at")
    serializer_class = CustomerProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["kyc_verified", "consent_marketing"]


# ==================== Land Assets Viewsets ====================

class ProjectViewSet(viewsets.ModelViewSet):
    """ViewSet for Project."""
    queryset = Project.objects.all().order_by("-created_at")
    serializer_class = ProjectSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    search_fields = ["name", "county", "sub_county", "ward"]
    filterset_fields = ["is_active", "legal_status", "planning_status", "marketing_launch_allowed"]
    
    @action(detail=True, methods=["post"])
    def launch_marketing(self, request, pk=None):
        """Launch marketing for project if allowed."""
        project = self.get_object()
        if not project.can_launch_marketing():
            return Response(
                {"error": "Marketing launch not allowed. Due diligence and subdivision pathway must be confirmed."},
                status=status.HTTP_400_BAD_REQUEST
            )
        project.marketing_launch_allowed = True
        project.marketing_launched_at = timezone.now()
        project.save()
        return Response({"message": "Marketing launched successfully"})


class ParcelViewSet(viewsets.ModelViewSet):
    """ViewSet for Parcel."""
    queryset = Parcel.objects.all().order_by("-created_at")
    serializer_class = ParcelSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filterset_fields = ["project", "legal_status", "planning_status", "tenure", "has_title_deed"]


class PlotViewSet(viewsets.ModelViewSet):
    """ViewSet for Plot."""
    queryset = Plot.objects.all().order_by("-created_at")
    serializer_class = PlotSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filterset_fields = ["parcel", "block", "legal_status", "ready_for_sale"]
    
    @action(detail=True, methods=["post"])
    def check_readiness(self, request, pk=None):
        """Check if plot is ready for sale."""
        plot = self.get_object()
        checked_by = request.user
        is_ready = PlotService.check_plot_readiness(plot, checked_by)
        if is_ready:
            return Response({"message": "Plot is ready for sale"})
        return Response(
            {"message": "Plot is not ready for sale. Check beacons, access road, and handover readiness."},
            status=status.HTTP_400_BAD_REQUEST
        )


# ==================== RBAC Viewsets ====================

class ApprovalRequestViewSet(viewsets.ModelViewSet):
    """ViewSet for ApprovalRequest."""
    queryset = ApprovalRequest.objects.all().order_by("-created_at")
    serializer_class = ApprovalRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "request_type", "workflow"]
    
    @action(detail=True, methods=["post"])
    def approve_step(self, request, pk=None):
        """Approve a specific step in approval workflow."""
        approval_request = self.get_object()
        step_type = request.data.get("step_type")  # "supervisor", "finance", "legal"
        
        if not step_type:
            return Response(
                {"error": "step_type is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            approval_request.approve_step(step_type, request.user)
            return Response({"message": f"{step_type} approval granted"})
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


# ==================== Inventory/Pricing Viewsets ====================

class ReservationViewSet(viewsets.ModelViewSet):
    """ViewSet for Reservation."""
    queryset = Reservation.objects.all().order_by("-created_at")
    serializer_class = ReservationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "plot", "customer", "extension_approved"]
    search_fields = ["reservation_number", "customer__email", "customer__phone"]
    
    @action(detail=True, methods=["post"])
    def extend(self, request, pk=None):
        """Extend reservation with approval."""
        reservation = self.get_object()
        new_expiry_date = request.data.get("new_expiry_date")
        
        if not new_expiry_date:
            return Response(
                {"error": "new_expiry_date is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            from datetime import datetime
            expiry = datetime.fromisoformat(new_expiry_date.replace("Z", "+00:00"))
            reservation.extend_reservation(expiry, request.user)
            return Response({"message": "Reservation extended successfully"})
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=["post"])
    def check_expired(self, request):
        """Check and auto-release expired reservations."""
        count = ReservationService.check_and_release_expired()
        return Response({"message": f"Checked {count} reservations"})


class QuoteViewSet(viewsets.ModelViewSet):
    """ViewSet for Quote."""
    queryset = Quote.objects.all().order_by("-created_at")
    serializer_class = QuoteSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "plot", "customer", "requires_approval"]


# ==================== Finance Viewsets ====================

class ReceiptViewSet(viewsets.ModelViewSet):
    """ViewSet for Receipt."""
    queryset = Receipt.objects.all().order_by("-created_at")
    serializer_class = ReceiptSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "payment_method", "is_cleared", "customer"]
    search_fields = ["receipt_number", "transaction_id", "mpesa_receipt"]
    
    @action(detail=True, methods=["post"])
    def post_receipt(self, request, pk=None):
        """Post receipt (Finance only)."""
        receipt = self.get_object()
        try:
            ReceiptService.post_receipt(receipt, request.user)
            return Response({"message": "Receipt posted successfully"})
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=["post"])
    def reverse(self, request, pk=None):
        """Reverse receipt with reason."""
        receipt = self.get_object()
        reason = request.data.get("reason")
        reason_code = request.data.get("reason_code", "OTHER")
        
        if not reason:
            return Response(
                {"error": "reason is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            reversal = ReceiptService.reverse_receipt(receipt, reason, reason_code, request.user)
            return Response({
                "message": "Receipt reversed successfully",
                "reversal_receipt_number": reversal.receipt_number
            })
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=["post"])
    def mark_cleared(self, request, pk=None):
        """Mark payment as cleared (Finance only)."""
        receipt = self.get_object()
        try:
            ReceiptService.mark_cleared(receipt, request.user)
            return Response({"message": "Payment marked as cleared"})
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class PaymentScheduleItemViewSet(viewsets.ModelViewSet):
    """ViewSet for PaymentScheduleItem."""
    queryset = PaymentScheduleItem.objects.all().order_by("due_date")
    serializer_class = PaymentScheduleItemSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["paid", "is_delinquent", "item_type", "schedule"]
    
    @action(detail=False, methods=["post"])
    def check_delinquency(self, request):
        """Check for delinquent payments."""
        from .tasks import check_payment_delinquency_task
        check_payment_delinquency_task.delay()
        return Response({"message": "Delinquency check started"})


class RefundViewSet(viewsets.ModelViewSet):
    """ViewSet for Refund."""
    queryset = Refund.objects.all().order_by("-created_at")
    serializer_class = RefundSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "entitlement_verified", "customer"]
    search_fields = ["refund_number", "payout_reference"]


# ==================== Pipeline Viewsets ====================

class PipelineInstanceViewSet(viewsets.ModelViewSet):
    """ViewSet for PipelineInstance."""
    queryset = PipelineInstance.objects.all().order_by("-created_at")
    serializer_class = PipelineInstanceSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["is_complete", "current_stage"]
    
    @action(detail=True, methods=["post"])
    def advance_stage(self, request, pk=None):
        """Advance pipeline to next stage."""
        pipeline = self.get_object()
        target_stage_id = request.data.get("target_stage_id")
        
        if not target_stage_id:
            return Response(
                {"error": "target_stage_id is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            from .models import PipelineStage
            target_stage = PipelineStage.objects.get(id=target_stage_id)
            PipelineService.advance_pipeline(pipeline, target_stage, request.user)
            return Response({"message": "Pipeline advanced successfully"})
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)





