"""
Django Admin configuration for Compliance Management
"""

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import *


# ============================================================================
# 1. GOVERNANCE AND COMPANY LAW
# ============================================================================

@admin.register(CompanyRegister)
class CompanyRegisterAdmin(admin.ModelAdmin):
    list_display = ['company_registration_number', 'incorporation_date', 'cr12_date', 'updated_at']
    search_fields = ['company_registration_number', 'registered_office_address']
    list_filter = ['incorporation_date', 'updated_at']
    readonly_fields = ['created_at', 'updated_at', 'updated_by']
    
    fieldsets = (
        ('Incorporation', {
            'fields': ('certificate_of_incorporation', 'incorporation_date', 'company_registration_number')
        }),
        ('Current Status', {
            'fields': ('cr12_report', 'cr12_date')
        }),
        ('Constitution', {
            'fields': ('company_constitution', 'constitution_version', 'constitution_effective_date')
        }),
        ('Office', {
            'fields': ('registered_office_address',)
        }),
        ('Audit Trail', {
            'fields': ('created_at', 'updated_at', 'updated_by'),
            'classes': ('collapse',)
        }),
    )


@admin.register(DirectorRegister)
class DirectorRegisterAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'status', 'appointment_date', 'filed_with_brs', 'filing_status']
    list_filter = ['status', 'filed_with_brs', 'appointment_date']
    search_fields = ['full_name', 'id_number', 'kra_pin']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Director Information', {
            'fields': ('full_name', 'id_number', 'kra_pin')
        }),
        ('Appointment Details', {
            'fields': ('appointment_date', 'resignation_date', 'status')
        }),
        ('BRS Filing', {
            'fields': ('filed_with_brs', 'filing_date', 'filing_reference', 'filing_document')
        }),
        ('Board Resolution', {
            'fields': ('board_minutes_reference',)
        }),
        ('Audit Trail', {
            'fields': ('created_at', 'updated_at', 'updated_by'),
            'classes': ('collapse',)
        }),
    )
    
    def filing_status(self, obj):
        if obj.filed_with_brs:
            return format_html('<span style="color: green;">✓ Filed</span>')
        return format_html('<span style="color: red;">✗ Not Filed</span>')
    filing_status.short_description = 'Filing Status'


@admin.register(ShareholderRegister)
class ShareholderRegisterAdmin(admin.ModelAdmin):
    list_display = ['shareholder_name', 'shareholder_type', 'number_of_shares', 'share_class', 'transferred', 'filed_with_brs']
    list_filter = ['shareholder_type', 'share_class', 'transferred', 'filed_with_brs']
    search_fields = ['shareholder_name', 'id_number', 'kra_pin']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(BeneficialOwnershipRegister)
class BeneficialOwnershipRegisterAdmin(admin.ModelAdmin):
    list_display = ['beneficial_owner_name', 'ownership_type', 'percentage_ownership', 'is_current', 'submitted_to_brs', 'submission_status']
    list_filter = ['ownership_type', 'is_current', 'submitted_to_brs', 'submission_date']
    search_fields = ['beneficial_owner_name', 'id_passport_number', 'nationality']
    readonly_fields = ['created_at', 'updated_at']
    
    def submission_status(self, obj):
        if obj.submitted_to_brs:
            return format_html('<span style="color: green;">✓ Submitted</span>')
        return format_html('<span style="color: orange;">⚠ Pending Submission</span>')
    submission_status.short_description = 'BRS Status'


@admin.register(BoardMeeting)
class BoardMeetingAdmin(admin.ModelAdmin):
    list_display = ['meeting_number', 'meeting_date', 'location', 'approved_by_chair']
    list_filter = ['meeting_date', 'approved_by_chair']
    search_fields = ['meeting_number', 'location']
    readonly_fields = ['created_at']


@admin.register(ShareholderMeeting)
class ShareholderMeetingAdmin(admin.ModelAdmin):
    list_display = ['meeting_number', 'meeting_type', 'meeting_date', 'location']
    list_filter = ['meeting_type', 'meeting_date']
    search_fields = ['meeting_number', 'location']
    readonly_fields = ['created_at']


@admin.register(DecisionLog)
class DecisionLogAdmin(admin.ModelAdmin):
    list_display = ['decision_title', 'decision_type', 'decision_date', 'approval_status', 'approved_by', 'implemented']
    list_filter = ['decision_type', 'approval_status', 'implemented', 'decision_date']
    search_fields = ['decision_title', 'decision_description']
    readonly_fields = ['created_at', 'created_by']
    
    fieldsets = (
        ('Decision', {
            'fields': ('decision_date', 'decision_type', 'decision_title', 'decision_description', 'rationale')
        }),
        ('Financial Impact', {
            'fields': ('estimated_value', 'financial_impact')
        }),
        ('Approval', {
            'fields': ('approval_status', 'approved_by', 'approval_date', 'approval_document')
        }),
        ('Implementation', {
            'fields': ('implemented', 'implementation_date', 'implementation_notes')
        }),
        ('Audit Trail', {
            'fields': ('created_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )


@admin.register(AnnualReturn)
class AnnualReturnAdmin(admin.ModelAdmin):
    list_display = ['financial_year_end', 'filing_due_date', 'filed', 'filing_date', 'filing_status']
    list_filter = ['filed', 'financial_year_end']
    search_fields = ['filing_reference', 'ecitizen_receipt_number']
    readonly_fields = ['created_at', 'updated_at']
    
    def filing_status(self, obj):
        if obj.filed:
            return format_html('<span style="color: green;">✓ Filed</span>')
        elif obj.filing_due_date < timezone.now().date():
            return format_html('<span style="color: red;">✗ Overdue</span>')
        return format_html('<span style="color: orange;">⚠ Pending</span>')
    filing_status.short_description = 'Status'


# ============================================================================
# 2. LICENSING AND PERMITS
# ============================================================================

@admin.register(LicensingMatrix)
class LicensingMatrixAdmin(admin.ModelAdmin):
    list_display = ['activity_name', 'activity_type', 'regulator_name', 'activity_live', 'permit_verified']
    list_filter = ['activity_type', 'regulator_name', 'activity_live', 'permit_verified']
    search_fields = ['activity_name', 'regulator_name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(EstateAgentRegistration)
class EstateAgentRegistrationAdmin(admin.ModelAdmin):
    list_display = ['practitioner_name', 'registration_type', 'registration_number', 'expiry_date', 'is_current', 'renewal_status']
    list_filter = ['registration_type', 'is_current', 'expiry_date']
    search_fields = ['practitioner_name', 'registration_number', 'certificate_number']
    readonly_fields = ['created_at', 'updated_at']
    
    def renewal_status(self, obj):
        if not obj.is_current:
            return format_html('<span style="color: red;">✗ Expired</span>')
        days_to_expiry = (obj.expiry_date - timezone.now().date()).days
        if days_to_expiry < 30:
            return format_html('<span style="color: orange;">⚠ Expires in {} days</span>', days_to_expiry)
        return format_html('<span style="color: green;">✓ Current</span>')
    renewal_status.short_description = 'Renewal Status'


@admin.register(NCARegistration)
class NCARegistrationAdmin(admin.ModelAdmin):
    list_display = ['registration_type', 'project_name', 'contractor_name', 'registration_number', 'registration_date', 'is_active']
    list_filter = ['registration_type', 'is_active', 'registration_date']
    search_fields = ['project_name', 'contractor_name', 'registration_number']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(CountyBusinessPermit)
class CountyBusinessPermitAdmin(admin.ModelAdmin):
    list_display = ['county_name', 'permit_number', 'business_activity', 'issue_date', 'expiry_date', 'renewal_status', 'is_active']
    list_filter = ['county_name', 'is_active', 'renewed', 'expiry_date']
    search_fields = ['county_name', 'permit_number', 'business_location']
    readonly_fields = ['created_at', 'updated_at']
    
    def renewal_status(self, obj):
        if obj.renewed:
            return format_html('<span style="color: green;">✓ Renewed</span>')
        elif obj.expiry_date < timezone.now().date():
            return format_html('<span style="color: red;">✗ Expired</span>')
        days_to_expiry = (obj.expiry_date - timezone.now().date()).days
        if days_to_expiry < 60:
            return format_html('<span style="color: orange;">⚠ Due in {} days</span>', days_to_expiry)
        return format_html('<span style="color: green;">✓ Valid</span>')
    renewal_status.short_description = 'Status'


# ============================================================================
# 3. LAND ACQUISITION AND DUE DILIGENCE
# ============================================================================

@admin.register(LandAcquisitionDueDiligence)
class LandAcquisitionDueDiligenceAdmin(admin.ModelAdmin):
    list_display = ['property_reference', 'status', 'proposed_purchase_price', 'all_clearances', 'all_sign_offs', 'final_approval']
    list_filter = ['status', 'deposit_paid', 'final_approval']
    search_fields = ['property_reference', 'property_description', 'property_location']
    readonly_fields = ['created_at', 'updated_at', 'created_by']
    
    fieldsets = (
        ('Property Information', {
            'fields': ('property_reference', 'property_description', 'property_location', 'proposed_purchase_price', 'deposit_amount', 'deposit_paid', 'deposit_paid_date', 'status')
        }),
        ('Land Search', {
            'fields': ('land_search_completed', 'land_search_date', 'land_search_document', 'registered_owner_verified', 'registered_owner_name', 'encumbrances_found', 'encumbrances_details', 'tenure_type', 'user_restrictions')
        }),
        ('Survey & Site Visit', {
            'fields': ('survey_verification_done', 'survey_report', 'boundaries_confirmed', 'access_confirmed', 'site_visit_completed', 'site_visit_date', 'site_visit_report')
        }),
        ('Clearances', {
            'fields': ('land_rates_cleared', 'land_rates_clearance_document', 'land_rent_cleared', 'land_rent_clearance_document')
        }),
        ('Consents', {
            'fields': ('spousal_consent_required', 'spousal_consent_obtained', 'spousal_consent_document', 'lender_consent_required', 'lender_consent_obtained', 'lender_consent_document', 'lcb_consent_required', 'lcb_consent_obtained', 'lcb_consent_document', 'lcb_application_date')
        }),
        ('Departmental Sign-Offs', {
            'fields': ('legal_sign_off', 'legal_sign_off_by', 'legal_sign_off_date', 'legal_comments', 'finance_sign_off', 'finance_sign_off_by', 'finance_sign_off_date', 'finance_comments', 'operations_sign_off', 'operations_sign_off_by', 'operations_sign_off_date', 'operations_comments')
        }),
        ('Final Approval', {
            'fields': ('final_approval', 'approved_by', 'approval_date', 'notes')
        }),
        ('Audit Trail', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )
    
    def all_clearances(self, obj):
        if obj.all_clearances_obtained():
            return format_html('<span style="color: green;">✓ Complete</span>')
        return format_html('<span style="color: orange;">⚠ Pending</span>')
    all_clearances.short_description = 'Clearances'
    
    def all_sign_offs(self, obj):
        if obj.all_sign_offs_complete():
            return format_html('<span style="color: green;">✓ Complete</span>')
        return format_html('<span style="color: orange;">⚠ Pending</span>')
    all_sign_offs.short_description = 'Sign-Offs'


# ============================================================================
# 4. PLANNING AND SUBDIVISION
# ============================================================================

@admin.register(SubdivisionProject)
class SubdivisionProjectAdmin(admin.ModelAdmin):
    list_display = ['project_name', 'project_reference', 'county', 'status', 'proposed_number_of_plots', 'county_approval_obtained', 'nema_approval_obtained']
    list_filter = ['status', 'county', 'county_approval_obtained', 'nema_approval_obtained']
    search_fields = ['project_name', 'project_reference', 'parent_parcel_number']
    readonly_fields = ['created_at', 'updated_at', 'created_by']


# ============================================================================
# 5. SURVEYING AND TITLING
# ============================================================================

@admin.register(SurveyorRegistration)
class SurveyorRegistrationAdmin(admin.ModelAdmin):
    list_display = ['surveyor_name', 'registration_number', 'licence_number', 'licence_expiry_date', 'is_active']
    list_filter = ['is_active', 'licence_expiry_date']
    search_fields = ['surveyor_name', 'surveyor_firm', 'registration_number']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(TitleRegistrationPack)
class TitleRegistrationPackAdmin(admin.ModelAdmin):
    list_display = ['parcel_number', 'status', 'qa_passed', 'registration_completed', 'audit_ready']
    list_filter = ['status', 'qa_passed', 'registration_completed', 'audit_ready']
    search_fields = ['parcel_number', 'title_number']
    readonly_fields = ['created_at', 'updated_at']


# ============================================================================
# 6. SALE AGREEMENTS AND CONSUMER PROTECTION
# ============================================================================

@admin.register(SaleAgreementTemplate)
class SaleAgreementTemplateAdmin(admin.ModelAdmin):
    list_display = ['template_name', 'template_type', 'template_version', 'effective_date', 'is_active', 'approved_by_legal']
    list_filter = ['template_type', 'is_active', 'approved_by_legal']
    search_fields = ['template_name']
    readonly_fields = ['created_at', 'updated_at', 'created_by']


@admin.register(PropertyListing)
class PropertyListingAdmin(admin.ModelAdmin):
    list_display = ['listing_reference', 'property_name', 'status', 'advertised_price', 'compliance_approved', 'go_live_date']
    list_filter = ['status', 'compliance_approved']
    search_fields = ['listing_reference', 'property_name', 'property_location']
    readonly_fields = ['created_at', 'updated_at', 'created_by']


# ============================================================================
# 7. CONVEYANCING
# ============================================================================

@admin.register(ConveyancingTransaction)
class ConveyancingTransactionAdmin(admin.ModelAdmin):
    list_display = ['transaction_reference', 'property_parcel_number', 'seller_name', 'buyer_name', 'status', 'sale_price', 'registration_completed']
    list_filter = ['status', 'registration_completed']
    search_fields = ['transaction_reference', 'property_parcel_number', 'seller_name', 'buyer_name']
    readonly_fields = ['created_at', 'updated_at', 'created_by']


# ============================================================================
# 8. TAX COMPLIANCE
# ============================================================================

@admin.register(TaxComplianceRegister)
class TaxComplianceRegisterAdmin(admin.ModelAdmin):
    list_display = ['tax_type', 'tax_period', 'tax_computed', 'filing_due_date', 'filed', 'paid', 'compliance_status']
    list_filter = ['tax_type', 'filed', 'paid', 'financial_year']
    search_fields = ['filing_reference', 'payment_reference']
    readonly_fields = ['created_at', 'updated_at']
    
    def compliance_status(self, obj):
        if obj.filed and obj.paid:
            return format_html('<span style="color: green;">✓ Compliant</span>')
        elif obj.filing_due_date < timezone.now().date():
            return format_html('<span style="color: red;">✗ Overdue</span>')
        return format_html('<span style="color: orange;">⚠ Pending</span>')
    compliance_status.short_description = 'Status'


@admin.register(VATRegistration)
class VATRegistrationAdmin(admin.ModelAdmin):
    list_display = ['vat_pin', 'registration_date', 'current_annual_turnover', 'standard_rate', 'is_active']
    list_filter = ['is_active']
    search_fields = ['vat_pin']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(CapitalGainsTaxTransaction)
class CapitalGainsTaxTransactionAdmin(admin.ModelAdmin):
    list_display = ['property_parcel_number', 'transaction_date', 'disposal_price', 'net_gain', 'cgt_amount', 'paid']
    list_filter = ['paid', 'transaction_date']
    search_fields = ['property_parcel_number', 'property_description']
    readonly_fields = ['created_at', 'updated_at', 'created_by', 'net_gain', 'cgt_amount']


# ============================================================================
# 9. AML/CFT COMPLIANCE
# ============================================================================

@admin.register(AMLProgram)
class AMLProgramAdmin(admin.ModelAdmin):
    list_display = ['program_version', 'effective_date', 'risk_assessment_date', 'next_review_date', 'is_current']
    list_filter = ['is_current', 'effective_date']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(CustomerDueDiligence)
class CustomerDueDiligenceAdmin(admin.ModelAdmin):
    list_display = ['customer_name', 'customer_type', 'risk_level', 'id_verified', 'sof_sow_verified', 'sanctions_screening_completed', 'cdd_approved']
    list_filter = ['customer_type', 'risk_level', 'cdd_approved', 'sanctions_hit']
    search_fields = ['customer_name', 'id_document_number']
    readonly_fields = ['created_at', 'updated_at', 'created_by']


@admin.register(SuspiciousActivityReport)
class SuspiciousActivityReportAdmin(admin.ModelAdmin):
    list_display = ['report_reference', 'customer_name', 'report_date', 'status', 'escalated_to_mlro', 'reported_to_frc']
    list_filter = ['status', 'escalated_to_mlro', 'reported_to_frc']
    search_fields = ['report_reference', 'customer_name']
    readonly_fields = ['created_at', 'updated_at', 'created_by']


# ============================================================================
# 10. DATA PROTECTION
# ============================================================================

@admin.register(DataProtectionProgram)
class DataProtectionProgramAdmin(admin.ModelAdmin):
    list_display = ['program_version', 'effective_date', 'odpc_registered', 'odpc_registration_number', 'is_current']
    list_filter = ['odpc_registered', 'is_current']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(DataProcessingActivity)
class DataProcessingActivityAdmin(admin.ModelAdmin):
    list_display = ['activity_name', 'lawful_basis', 'controller_processor_status', 'privacy_notice_provided', 'is_active']
    list_filter = ['lawful_basis', 'controller_processor_status', 'is_active']
    search_fields = ['activity_name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(DataBreachIncident)
class DataBreachIncidentAdmin(admin.ModelAdmin):
    list_display = ['incident_reference', 'incident_date', 'severity', 'breach_contained', 'odpc_notified', 'remediation_completed']
    list_filter = ['severity', 'breach_contained', 'odpc_notified', 'remediation_completed']
    search_fields = ['incident_reference']
    readonly_fields = ['created_at', 'updated_at', 'reported_by']


# ============================================================================
# 11. WORKPLACE HEALTH, SAFETY, AND EMPLOYMENT
# ============================================================================

@admin.register(OccupationalSafetyProgram)
class OccupationalSafetyProgramAdmin(admin.ModelAdmin):
    list_display = ['program_version', 'effective_date', 'risk_assessment_completed', 'last_audit_date', 'next_audit_due_date', 'is_current']
    list_filter = ['is_current', 'annual_audit_required']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(SafetyIncident)
class SafetyIncidentAdmin(admin.ModelAdmin):
    list_display = ['incident_reference', 'incident_date', 'incident_type', 'severity', 'investigation_completed', 'ministry_notified']
    list_filter = ['incident_type', 'severity', 'investigation_completed', 'ministry_notified']
    search_fields = ['incident_reference', 'person_affected']
    readonly_fields = ['created_at', 'updated_at', 'reported_by']


@admin.register(EmploymentContract)
class EmploymentContractAdmin(admin.ModelAdmin):
    list_display = ['employee_name', 'job_title', 'contract_type', 'status', 'start_date', 'termination_date']
    list_filter = ['contract_type', 'status', 'department']
    search_fields = ['employee_name', 'employee_id_number', 'job_title']
    readonly_fields = ['created_at', 'updated_at', 'created_by']


# ============================================================================
# 12. PAYROLL COMPLIANCE
# ============================================================================

@admin.register(PayrollPeriod)
class PayrollPeriodAdmin(admin.ModelAdmin):
    list_display = ['payroll_reference', 'payroll_month', 'gross_pay_total', 'net_pay_total', 'status', 'payroll_locked']
    list_filter = ['status', 'payroll_locked', 'payroll_month']
    search_fields = ['payroll_reference']
    readonly_fields = ['created_at', 'updated_at', 'created_by']


@admin.register(PAYERemittance)
class PAYERemittanceAdmin(admin.ModelAdmin):
    list_display = ['payroll_period', 'paye_amount', 'due_date', 'filed_on_itax', 'payment_made', 'compliance_status']
    list_filter = ['filed_on_itax', 'payment_made', 'due_date']
    readonly_fields = ['created_at', 'updated_at']
    
    def compliance_status(self, obj):
        if obj.filed_on_itax and obj.payment_made:
            return format_html('<span style="color: green;">✓ Complete</span>')
        elif obj.due_date < timezone.now().date():
            return format_html('<span style="color: red;">✗ Overdue</span>')
        return format_html('<span style="color: orange;">⚠ Pending</span>')
    compliance_status.short_description = 'Status'


@admin.register(AffordableHousingLevyRemittance)
class AffordableHousingLevyRemittanceAdmin(admin.ModelAdmin):
    list_display = ['payroll_period', 'ahl_amount', 'due_date', 'filed_on_itax', 'payment_made']
    list_filter = ['filed_on_itax', 'payment_made', 'due_date']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(SocialHealthInsuranceRemittance)
class SocialHealthInsuranceRemittanceAdmin(admin.ModelAdmin):
    list_display = ['payroll_period', 'shif_amount', 'due_date', 'filed', 'payment_made']
    list_filter = ['filed', 'payment_made', 'due_date']
    readonly_fields = ['created_at', 'updated_at']


# ============================================================================
# 13. COMPLIANCE REGISTER AND CALENDAR
# ============================================================================

@admin.register(ComplianceObligation)
class ComplianceObligationAdmin(admin.ModelAdmin):
    list_display = ['obligation_name', 'regulator', 'frequency', 'risk_level', 'next_due_date', 'responsible_person', 'is_active']
    list_filter = ['regulator', 'frequency', 'risk_level', 'is_active']
    search_fields = ['obligation_name', 'obligation_description']
    readonly_fields = ['created_at', 'updated_at', 'created_by']
    
    fieldsets = (
        ('Obligation Details', {
            'fields': ('obligation_name', 'obligation_description', 'regulator', 'legal_basis')
        }),
        ('Risk & Frequency', {
            'fields': ('frequency', 'risk_level')
        }),
        ('Ownership', {
            'fields': ('responsible_person', 'backup_person', 'evidence_required')
        }),
        ('Calendar', {
            'fields': ('next_due_date', 'reminder_days_before')
        }),
        ('Status', {
            'fields': ('is_active', 'notes')
        }),
        ('Audit Trail', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )


@admin.register(ComplianceMonthlySignOff)
class ComplianceMonthlySignOffAdmin(admin.ModelAdmin):
    list_display = ['meeting_reference', 'meeting_month', 'meeting_date', 'all_items_reviewed', 'signed_off_by']
    list_filter = ['all_items_reviewed', 'meeting_month']
    search_fields = ['meeting_reference']
    readonly_fields = ['created_at', 'updated_at', 'created_by']


@admin.register(ComplianceTaskExecution)
class ComplianceTaskExecutionAdmin(admin.ModelAdmin):
    list_display = ['obligation', 'due_date', 'status', 'assigned_to', 'completed_by', 'signed_off', 'status_icon']
    list_filter = ['status', 'signed_off', 'due_date']
    search_fields = ['obligation__obligation_name']
    readonly_fields = ['created_at', 'updated_at']
    
    def status_icon(self, obj):
        if obj.status == 'COMPLETED':
            return format_html('<span style="color: green;">✓</span>')
        elif obj.status == 'OVERDUE':
            return format_html('<span style="color: red;">✗</span>')
        return format_html('<span style="color: orange;">⚠</span>')
    status_icon.short_description = ''


@admin.register(AuditFolder)
class AuditFolderAdmin(admin.ModelAdmin):
    list_display = ['folder_name', 'regulator', 'is_complete', 'last_reviewed_date', 'is_active']
    list_filter = ['regulator', 'is_complete', 'is_active']
    search_fields = ['folder_name', 'folder_path']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(ComplianceCalendar)
class ComplianceCalendarAdmin(admin.ModelAdmin):
    list_display = ['filing_type', 'period_covered', 'due_date', 'completed', 'reminder_sent', 'days_until_due']
    list_filter = ['filing_type', 'completed', 'reminder_sent', 'due_date']
    search_fields = ['filing_description', 'completion_reference']
    readonly_fields = ['created_at', 'updated_at', 'created_by']
    
    def days_until_due(self, obj):
        if obj.completed:
            return format_html('<span style="color: green;">Completed</span>')
        days = (obj.due_date - timezone.now().date()).days
        if days < 0:
            return format_html('<span style="color: red;">{} days overdue</span>', abs(days))
        elif days < 7:
            return format_html('<span style="color: orange;">{} days left</span>', days)
        return format_html('<span style="color: green;">{} days left</span>', days)
    days_until_due.short_description = 'Time Remaining'


# Import timezone for date comparisons
from django.utils import timezone





