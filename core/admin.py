"""
Django admin configuration for core business logic models.
"""
from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from .models import (
    # Party
    Party, LeadProfile, CustomerProfile, VendorProfile, StaffProfile,
    # Land Assets
    Project, Parcel, Block, Plot,
    # RBAC
    DataScope, RoleDataScope, UserDataScope, ApprovalWorkflow, ApprovalRequest, DiscountBand,
    # Pipeline
    PipelineStage, PipelineInstance, PipelineAuditEvent, StageGateRule,
    # Land Sourcing
    SourcingCase, AcquisitionWorkflow, BrokerEngagement, AcquisitionCost,
    # Legal/Compliance
    DueDiligenceChecklist, DueDiligenceChecklistItem, DueDiligenceRecord,
    DueDiligenceItemCompletion, ComplianceRecord, ContractTemplate, DocumentCustody,
    TitleReleaseChecklist,
    # Survey/Planning
    ProjectPlanning, SurveyInstruction, MutationPlan, SubdivisionPlan,
    PlotReadinessCheck, PlotGeometryChange,
    # Inventory/Pricing
    PriceList, PriceListItem, PlotInventory, Reservation, Quote,
    # Finance
    Receipt, PaymentSchedule, PaymentScheduleItem, Refund, DailyReconciliation, Commission,
    # Cost Ledger
    CostCode, CostLedgerEntry, ProjectBudget, ProfitabilityReport,
    # Procurement
    PurchaseRequest, VendorQuote, LogisticsAsset, AssetUsage, FieldSchedule,
)


# ==================== Party Models ====================

@admin.register(Party)
class PartyAdmin(admin.ModelAdmin):
    list_display = ("full_name", "email", "phone", "national_id", "fingerprint_short", "created_at")
    search_fields = ("email", "phone", "national_id", "first_name", "last_name")
    list_filter = ("created_at",)
    readonly_fields = ("fingerprint", "created_at", "updated_at")
    
    def fingerprint_short(self, obj):
        return obj.fingerprint[:16] + "..." if obj.fingerprint else "-"
    fingerprint_short.short_description = "Fingerprint"


@admin.register(LeadProfile)
class LeadProfileAdmin(admin.ModelAdmin):
    list_display = ("party", "source", "status", "consent_status", "created_at")
    list_filter = ("source", "status", "consent_status", "created_at")
    search_fields = ("party__email", "party__phone", "party__first_name", "party__last_name")


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ("party", "kyc_verified", "consent_marketing", "created_at")
    list_filter = ("kyc_verified", "consent_marketing", "consent_contact", "consent_sms")


@admin.register(VendorProfile)
class VendorProfileAdmin(admin.ModelAdmin):
    list_display = ("party", "vendor_type", "kyc_verified", "created_at")
    list_filter = ("vendor_type", "kyc_verified")


@admin.register(StaffProfile)
class StaffProfileAdmin(admin.ModelAdmin):
    list_display = ("party", "employee_id", "branch", "territory", "department", "is_active")
    list_filter = ("branch", "territory", "department", "is_active")
    search_fields = ("employee_id", "party__email", "party__first_name", "party__last_name")


# ==================== Land Assets ====================

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "county", "legal_status", "planning_status", "marketing_launch_allowed", "is_active")
    list_filter = ("legal_status", "planning_status", "marketing_launch_allowed", "is_active", "county")
    search_fields = ("name", "county", "sub_county", "ward")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Parcel)
class ParcelAdmin(admin.ModelAdmin):
    list_display = ("parcel_number", "project", "title_number", "legal_status", "planning_status", "has_title_deed")
    list_filter = ("legal_status", "planning_status", "tenure", "has_title_deed", "beaconed")
    search_fields = ("parcel_number", "title_number", "project__name")
    raw_id_fields = ("project",)


@admin.register(Block)
class BlockAdmin(admin.ModelAdmin):
    list_display = ("block_number", "parcel", "acreage", "size_sqm")
    search_fields = ("block_number", "parcel__parcel_number")
    raw_id_fields = ("parcel",)


@admin.register(Plot)
class PlotAdmin(admin.ModelAdmin):
    list_display = ("plot_number", "parcel", "block", "legal_status", "ready_for_sale", "beacons_installed")
    list_filter = ("legal_status", "planning_status", "ready_for_sale", "beacons_installed", "access_road_ready")
    search_fields = ("plot_number", "parcel__parcel_number")
    raw_id_fields = ("parcel", "block")


# ==================== RBAC ====================

@admin.register(DataScope)
class DataScopeAdmin(admin.ModelAdmin):
    list_display = ("scope_type", "scope_value", "is_active", "created_at")
    list_filter = ("scope_type", "is_active")


@admin.register(ApprovalWorkflow)
class ApprovalWorkflowAdmin(admin.ModelAdmin):
    list_display = ("name", "workflow_type", "requires_supervisor", "requires_finance", "requires_legal", "is_active")
    list_filter = ("workflow_type", "is_active")


@admin.register(ApprovalRequest)
class ApprovalRequestAdmin(admin.ModelAdmin):
    list_display = ("request_type", "requested_by", "status", "supervisor_approved", "finance_approved", "legal_approved", "created_at")
    list_filter = ("status", "request_type", "supervisor_approved", "finance_approved", "legal_approved")
    search_fields = ("requested_by__email", "reason")
    readonly_fields = ("created_at", "updated_at", "approved_at", "rejected_at")


@admin.register(DiscountBand)
class DiscountBandAdmin(admin.ModelAdmin):
    list_display = ("name", "min_discount_percent", "max_discount_percent", "requires_approval", "is_active")
    list_filter = ("requires_approval", "is_active")


# ==================== Pipeline ====================

@admin.register(PipelineStage)
class PipelineStageAdmin(admin.ModelAdmin):
    list_display = ("name", "stage_type", "order", "default_owner_role", "is_active")
    list_filter = ("stage_type", "is_active")
    ordering = ("order",)


@admin.register(PipelineInstance)
class PipelineInstanceAdmin(admin.ModelAdmin):
    list_display = ("content_object", "current_stage", "current_stage_owner", "is_complete", "created_at")
    list_filter = ("is_complete", "current_stage", "created_at")
    search_fields = ("current_stage_owner__email",)
    readonly_fields = ("created_at", "updated_at", "completed_at")


@admin.register(PipelineAuditEvent)
class PipelineAuditEventAdmin(admin.ModelAdmin):
    list_display = ("pipeline_instance", "from_stage", "to_stage", "changed_by", "timestamp")
    list_filter = ("timestamp", "to_stage")
    search_fields = ("changed_by__email",)
    readonly_fields = ("timestamp",)


# ==================== Land Sourcing ====================

@admin.register(SourcingCase)
class SourcingCaseAdmin(admin.ModelAdmin):
    list_display = ("case_number", "county", "proposed_price", "status", "created_by", "created_at")
    list_filter = ("status", "county", "broker_engaged", "created_at")
    search_fields = ("case_number", "county", "sub_county")
    readonly_fields = ("case_number", "created_at", "updated_at", "approved_at")


@admin.register(AcquisitionWorkflow)
class AcquisitionWorkflowAdmin(admin.ModelAdmin):
    list_display = ("sourcing_case", "status", "offer_letter_sent", "deposit_paid", "due_diligence_legal_signoff", "completion_paid")
    list_filter = ("status", "offer_letter_sent", "deposit_paid", "due_diligence_legal_signoff", "completion_paid")


@admin.register(BrokerEngagement)
class BrokerEngagementAdmin(admin.ModelAdmin):
    list_display = ("broker_name", "sourcing_case", "agreement_written", "commission_pre_approved", "commission_paid")
    list_filter = ("agreement_written", "commission_pre_approved", "commission_paid")


# ==================== Legal/Compliance ====================

@admin.register(DueDiligenceChecklist)
class DueDiligenceChecklistAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "created_at")
    list_filter = ("is_active",)


class DueDiligenceChecklistItemInline(admin.TabularInline):
    model = DueDiligenceChecklistItem
    extra = 0


@admin.register(DueDiligenceRecord)
class DueDiligenceRecordAdmin(admin.ModelAdmin):
    list_display = ("sourcing_case", "checklist", "status", "encumbrances_found", "caveats_found", "disputes_found", "completed_at")
    list_filter = ("status", "encumbrances_found", "caveats_found", "disputes_found")


@admin.register(ComplianceRecord)
class ComplianceRecordAdmin(admin.ModelAdmin):
    list_display = ("compliance_type", "status", "project", "parcel", "verified_at")
    list_filter = ("compliance_type", "status")
    raw_id_fields = ("project", "parcel")


@admin.register(ContractTemplate)
class ContractTemplateAdmin(admin.ModelAdmin):
    list_display = ("name", "template_type", "version", "status", "approved_at")
    list_filter = ("template_type", "status", "is_active")
    search_fields = ("name", "version")


@admin.register(DocumentCustody)
class DocumentCustodyAdmin(admin.ModelAdmin):
    list_display = ("document_name", "document_type", "status", "owner", "checked_out_by", "checked_out_at")
    list_filter = ("document_type", "status", "is_sensitive", "requires_dual_control")
    search_fields = ("document_name",)


# ==================== Inventory/Pricing ====================

@admin.register(PriceList)
class PriceListAdmin(admin.ModelAdmin):
    list_display = ("name", "version", "status", "effective_from", "effective_to", "approved_at")
    list_filter = ("status", "effective_from", "effective_to")
    search_fields = ("name", "version")


@admin.register(PlotInventory)
class PlotInventoryAdmin(admin.ModelAdmin):
    list_display = ("plot", "status", "current_price", "currency", "updated_at")
    list_filter = ("status", "currency")
    raw_id_fields = ("plot",)


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ("reservation_number", "plot", "customer", "locked_price", "status", "expiry_date", "created_at")
    list_filter = ("status", "expiry_date", "extension_approved", "created_at")
    search_fields = ("reservation_number", "customer__email", "customer__phone")
    raw_id_fields = ("plot", "customer")
    readonly_fields = ("reservation_number", "created_at", "updated_at")


@admin.register(Quote)
class QuoteAdmin(admin.ModelAdmin):
    list_display = ("quote_number", "plot", "customer", "quoted_price", "status", "quote_date", "expiry_date")
    list_filter = ("status", "quote_date", "expiry_date", "requires_approval")
    search_fields = ("quote_number", "customer__email")
    raw_id_fields = ("plot", "customer")


# ==================== Finance ====================

@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    list_display = ("receipt_number", "customer", "amount", "currency", "payment_method", "status", "is_cleared", "posted_at")
    list_filter = ("status", "payment_method", "is_cleared", "is_reversal", "posted_at")
    search_fields = ("receipt_number", "transaction_id", "mpesa_receipt", "bank_reference", "customer__email")
    readonly_fields = ("receipt_number", "created_at", "updated_at", "posted_at", "cleared_at")


@admin.register(PaymentSchedule)
class PaymentScheduleAdmin(admin.ModelAdmin):
    list_display = ("reservation", "total_amount", "currency", "created_at")
    raw_id_fields = ("reservation",)


@admin.register(PaymentScheduleItem)
class PaymentScheduleItemAdmin(admin.ModelAdmin):
    list_display = ("schedule", "due_date", "amount", "item_type", "paid", "is_delinquent")
    list_filter = ("paid", "is_delinquent", "item_type", "due_date")
    raw_id_fields = ("schedule", "receipt")


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = ("refund_number", "customer", "amount", "status", "entitlement_verified", "approved_at", "payout_reference")
    list_filter = ("status", "entitlement_verified", "approved_at")
    search_fields = ("refund_number", "payout_reference", "customer__email")
    readonly_fields = ("refund_number", "created_at", "updated_at", "approved_at", "processed_at")


@admin.register(DailyReconciliation)
class DailyReconciliationAdmin(admin.ModelAdmin):
    list_display = ("reconciliation_date", "total_collections", "is_reconciled", "reconciled_at")
    list_filter = ("is_reconciled", "reconciliation_date")
    readonly_fields = ("created_at", "updated_at", "reconciled_at")


# ==================== Cost Ledger ====================

@admin.register(CostCode)
class CostCodeAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "category", "is_active")
    list_filter = ("category", "is_active")
    search_fields = ("code", "name")


@admin.register(CostLedgerEntry)
class CostLedgerEntryAdmin(admin.ModelAdmin):
    list_display = ("cost_code", "project", "parcel", "plot", "amount", "currency", "posted_at")
    list_filter = ("cost_code", "currency", "posted_at", "is_allocated")
    raw_id_fields = ("project", "parcel", "plot", "vendor", "posted_by")
    search_fields = ("description", "budget_line")


@admin.register(ProjectBudget)
class ProjectBudgetAdmin(admin.ModelAdmin):
    list_display = ("project", "total_budget", "overrun_alert_sent", "overrun_approved", "created_at")
    list_filter = ("overrun_alert_sent", "overrun_approved")
    raw_id_fields = ("project", "created_by", "overrun_approved_by")


# ==================== Procurement ====================

@admin.register(PurchaseRequest)
class PurchaseRequestAdmin(admin.ModelAdmin):
    list_display = ("request_number", "budget_line", "total_amount", "status", "requires_competitive_quote", "created_at")
    list_filter = ("status", "requires_competitive_quote", "competitive_quote_exception")
    search_fields = ("request_number", "budget_line", "business_purpose")
    readonly_fields = ("request_number", "created_at", "updated_at", "approved_at")


@admin.register(VendorQuote)
class VendorQuoteAdmin(admin.ModelAdmin):
    list_display = ("vendor", "purchase_request", "quote_amount", "is_selected", "received_at")
    list_filter = ("is_selected", "received_at")
    raw_id_fields = ("vendor", "purchase_request")


@admin.register(LogisticsAsset)
class LogisticsAssetAdmin(admin.ModelAdmin):
    list_display = ("name", "asset_type", "registration_number", "is_tracked", "assigned_to", "is_active")
    list_filter = ("asset_type", "is_tracked", "is_active")
    search_fields = ("name", "registration_number")


@admin.register(FieldSchedule)
class FieldScheduleAdmin(admin.ModelAdmin):
    list_display = ("staff", "schedule_date", "start_time", "location", "activity_type", "is_completed")
    list_filter = ("schedule_date", "is_completed", "activity_type")
    raw_id_fields = ("staff", "project", "parcel", "vehicle", "created_by")


