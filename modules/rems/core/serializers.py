"""
Serializers for core business logic models.
"""
from rest_framework import serializers
from .models import (
    Party, LeadProfile, CustomerProfile, VendorProfile, StaffProfile,
    Project, Parcel, Block, Plot,
    DataScope, ApprovalWorkflow, ApprovalRequest, DiscountBand,
    PipelineStage, PipelineInstance, PipelineAuditEvent,
    SourcingCase, AcquisitionWorkflow, BrokerEngagement,
    DueDiligenceChecklist, DueDiligenceRecord, ComplianceRecord,
    ContractTemplate, DocumentCustody, TitleReleaseChecklist,
    PriceList, PriceListItem, PlotInventory, Reservation, Quote,
    Receipt, PaymentSchedule, PaymentScheduleItem, Refund,
    DailyReconciliation, Commission,
    CostCode, CostLedgerEntry, ProjectBudget, ProfitabilityReport,
    PurchaseRequest, VendorQuote, LogisticsAsset, AssetUsage, FieldSchedule,
)


# ==================== Party Serializers ====================

class PartySerializer(serializers.ModelSerializer):
    """Serializer for Party model."""
    profile_type = serializers.SerializerMethodField()
    
    class Meta:
        model = Party
        fields = [
            "id", "email", "phone", "national_id", "kra_pin", "cookie_identifier",
            "first_name", "last_name", "company_name", "fingerprint",
            "profile_type", "created_at", "updated_at"
        ]
        read_only_fields = ["id", "fingerprint", "created_at", "updated_at"]
    
    def get_profile_type(self, obj):
        return obj.get_profile_type()


class LeadProfileSerializer(serializers.ModelSerializer):
    """Serializer for LeadProfile."""
    party = PartySerializer(read_only=True)
    party_id = serializers.UUIDField(write_only=True, required=False)
    
    class Meta:
        model = LeadProfile
        fields = "__all__"


class CustomerProfileSerializer(serializers.ModelSerializer):
    """Serializer for CustomerProfile."""
    party = PartySerializer(read_only=True)
    party_id = serializers.UUIDField(write_only=True, required=False)
    
    class Meta:
        model = CustomerProfile
        fields = "__all__"


# ==================== Land Assets Serializers ====================

class ProjectSerializer(serializers.ModelSerializer):
    """Serializer for Project."""
    can_launch_marketing = serializers.SerializerMethodField()
    
    class Meta:
        model = Project
        fields = "__all__"
        read_only_fields = ["id", "created_at", "updated_at"]
    
    def get_can_launch_marketing(self, obj):
        return obj.can_launch_marketing()


class ParcelSerializer(serializers.ModelSerializer):
    """Serializer for Parcel."""
    project_name = serializers.CharField(source="project.name", read_only=True)
    
    class Meta:
        model = Parcel
        fields = "__all__"
        read_only_fields = ["id", "created_at", "updated_at"]


class PlotSerializer(serializers.ModelSerializer):
    """Serializer for Plot."""
    parcel_name = serializers.CharField(source="parcel.parcel_number", read_only=True)
    project_name = serializers.CharField(source="project.name", read_only=True)
    
    class Meta:
        model = Plot
        fields = "__all__"
        read_only_fields = ["id", "created_at", "updated_at"]


# ==================== RBAC Serializers ====================

class ApprovalRequestSerializer(serializers.ModelSerializer):
    """Serializer for ApprovalRequest."""
    requested_by_email = serializers.CharField(source="requested_by.email", read_only=True)
    is_fully_approved = serializers.SerializerMethodField()
    
    class Meta:
        model = ApprovalRequest
        fields = "__all__"
        read_only_fields = [
            "id", "created_at", "updated_at", "approved_at", "rejected_at",
            "supervisor_approved_at", "finance_approved_at", "legal_approved_at"
        ]
    
    def get_is_fully_approved(self, obj):
        return obj.is_fully_approved()


# ==================== Pipeline Serializers ====================

class PipelineInstanceSerializer(serializers.ModelSerializer):
    """Serializer for PipelineInstance."""
    current_stage_name = serializers.CharField(source="current_stage.name", read_only=True)
    can_advance = serializers.SerializerMethodField()
    
    class Meta:
        model = PipelineInstance
        fields = "__all__"
        read_only_fields = ["id", "created_at", "updated_at", "completed_at"]
    
    def get_can_advance(self, obj):
        # This would check if can advance to next stage
        return True  # Simplified


# ==================== Inventory/Pricing Serializers ====================

class ReservationSerializer(serializers.ModelSerializer):
    """Serializer for Reservation."""
    plot_number = serializers.CharField(source="plot.plot_number", read_only=True)
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)
    is_expired = serializers.SerializerMethodField()
    
    class Meta:
        model = Reservation
        fields = "__all__"
        read_only_fields = ["id", "reservation_number", "created_at", "updated_at"]
    
    def get_is_expired(self, obj):
        return obj.is_expired()


class QuoteSerializer(serializers.ModelSerializer):
    """Serializer for Quote."""
    plot_number = serializers.CharField(source="plot.plot_number", read_only=True)
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)
    
    class Meta:
        model = Quote
        fields = "__all__"
        read_only_fields = ["id", "quote_number", "created_at", "updated_at"]


# ==================== Finance Serializers ====================

class ReceiptSerializer(serializers.ModelSerializer):
    """Serializer for Receipt."""
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)
    
    class Meta:
        model = Receipt
        fields = "__all__"
        read_only_fields = [
            "id", "receipt_number", "created_at", "updated_at",
            "posted_at", "cleared_at"
        ]


class PaymentScheduleItemSerializer(serializers.ModelSerializer):
    """Serializer for PaymentScheduleItem."""
    is_overdue = serializers.SerializerMethodField()
    
    class Meta:
        model = PaymentScheduleItem
        fields = "__all__"
        read_only_fields = ["id", "created_at", "updated_at", "delinquency_flagged_at"]
    
    def get_is_overdue(self, obj):
        from django.utils import timezone
        return not obj.paid and timezone.now() > obj.due_date


class RefundSerializer(serializers.ModelSerializer):
    """Serializer for Refund."""
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)
    
    class Meta:
        model = Refund
        fields = "__all__"
        read_only_fields = [
            "id", "refund_number", "created_at", "updated_at",
            "approved_at", "processed_at"
        ]


# ==================== Cost Ledger Serializers ====================

class CostLedgerEntrySerializer(serializers.ModelSerializer):
    """Serializer for CostLedgerEntry."""
    cost_code_name = serializers.CharField(source="cost_code.name", read_only=True)
    
    class Meta:
        model = CostLedgerEntry
        fields = "__all__"
        read_only_fields = ["id", "posted_at", "created_at"]


# ==================== Procurement Serializers ====================

class PurchaseRequestSerializer(serializers.ModelSerializer):
    """Serializer for PurchaseRequest."""
    created_by_email = serializers.CharField(source="created_by.email", read_only=True)
    project_name = serializers.CharField(source="project.name", read_only=True, allow_null=True)
    
    class Meta:
        model = PurchaseRequest
        fields = "__all__"
        read_only_fields = ["id", "request_number", "created_at", "updated_at", "approved_at"]





