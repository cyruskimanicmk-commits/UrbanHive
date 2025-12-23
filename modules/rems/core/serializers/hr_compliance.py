"""
Serializers for HR Compliance models
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from modules.rems.core.models import (
    HRCompliancePolicy,
    EmployeeHandbook,
    HandbookAcknowledgement,
    ComplianceCalendar,
    EmployeeRecord,
    EmploymentContract,
    OnboardingChecklist,
    TimeAndAttendanceRecord,
    ShiftRoster,
    LeaveApplication,
    LeaveBalance,
    WageOrder,
    StatutoryDeductionRate,
    Payslip,
    StatutoryRemittance,
    SafetyHealthPolicy,
    SafetyHealthAudit,
    CorrectiveAction,
    WorkInjuryIncident,
    EqualOpportunityPolicy,
    SexualHarassmentPolicy,
    DisciplinaryCase,
    TerminationRecord,
    EmployeeDocument,
    HRDataAccessLog,
    DataProtectionConsent,
)

User = get_user_model()


# ==================== EMPLOYEE MANAGEMENT ====================

class EmployeeRecordSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True, allow_null=True)
    
    class Meta:
        model = EmployeeRecord
        fields = [
            'id', 'staff_number', 'first_name', 'middle_name', 'last_name', 'full_name',
            'national_id', 'kra_pin', 'nssf_number', 'shif_number',
            'email', 'phone_number', 'alternative_phone',
            'job_title', 'department', 'branch',
            'date_of_joining', 'probation_end_date', 'confirmation_date', 'termination_date',
            'employment_status', 'employment_type',
            'reports_to', 'user', 'user_email',
            'consent_to_data_processing', 'consent_date',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'full_name', 'user_email']
        extra_kwargs = {
            'national_id': {'write_only': True},
            'kra_pin': {'write_only': True},
        }


class EmployeeRecordListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing employees"""
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    
    class Meta:
        model = EmployeeRecord
        fields = [
            'id', 'staff_number', 'full_name', 'job_title', 'department',
            'employment_status', 'date_of_joining'
        ]


class EmploymentContractSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.get_full_name', read_only=True)
    employer_signatory_name = serializers.CharField(source='employer_signatory.get_full_name', read_only=True)
    
    class Meta:
        model = EmploymentContract
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class OnboardingChecklistSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.get_full_name', read_only=True)
    completion_status = serializers.SerializerMethodField()
    
    class Meta:
        model = OnboardingChecklist
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_completion_status(self, obj):
        return obj.check_completion()


# ==================== TIME & ATTENDANCE ====================

class TimeAndAttendanceRecordSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.get_full_name', read_only=True)
    
    class Meta:
        model = TimeAndAttendanceRecord
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class ShiftRosterSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.get_full_name', read_only=True)
    
    class Meta:
        model = ShiftRoster
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class LeaveApplicationSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.get_full_name', read_only=True)
    leave_type_display = serializers.CharField(source='get_leave_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = LeaveApplication
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class LeaveBalanceSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.get_full_name', read_only=True)
    
    class Meta:
        model = LeaveBalance
        fields = '__all__'
        read_only_fields = ['updated_at']


# ==================== PAYROLL ====================

class WageOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = WageOrder
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class StatutoryDeductionRateSerializer(serializers.ModelSerializer):
    deduction_type_display = serializers.CharField(source='get_deduction_type_display', read_only=True)
    
    class Meta:
        model = StatutoryDeductionRate
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class PayslipSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.get_full_name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Payslip
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'is_locked', 'locked_at']


class PayslipSummarySerializer(serializers.ModelSerializer):
    """Lightweight serializer for payslip lists"""
    employee_name = serializers.CharField(source='employee.get_full_name', read_only=True)
    
    class Meta:
        model = Payslip
        fields = [
            'id', 'payslip_number', 'employee', 'employee_name',
            'period_month', 'period_year', 'payment_date',
            'gross_pay', 'total_deductions', 'net_pay', 'status'
        ]


class StatutoryRemittanceSerializer(serializers.ModelSerializer):
    remittance_type_display = serializers.CharField(source='get_remittance_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    days_until_due = serializers.SerializerMethodField()
    
    class Meta:
        model = StatutoryRemittance
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_days_until_due(self, obj):
        from django.utils import timezone
        if obj.due_date:
            delta = obj.due_date - timezone.now().date()
            return delta.days
        return None


# ==================== SAFETY & HEALTH ====================

class SafetyHealthPolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = SafetyHealthPolicy
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class SafetyHealthAuditSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = SafetyHealthAudit
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class CorrectiveActionSerializer(serializers.ModelSerializer):
    audit_reference = serializers.CharField(source='audit.audit_reference', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    is_overdue = serializers.SerializerMethodField()
    
    class Meta:
        model = CorrectiveAction
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_is_overdue(self, obj):
        from django.utils import timezone
        if obj.target_completion_date:
            return timezone.now().date() > obj.target_completion_date and obj.status not in ['COMPLETED', 'VERIFIED', 'CLOSED']
        return False


class WorkInjuryIncidentSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.get_full_name', read_only=True, allow_null=True)
    severity_display = serializers.CharField(source='get_severity_display', read_only=True)
    
    class Meta:
        model = WorkInjuryIncident
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


# ==================== DISCIPLINE & TERMINATION ====================

class DisciplinaryCaseSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.get_full_name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    decision_display = serializers.CharField(source='get_decision_display', read_only=True)
    
    class Meta:
        model = DisciplinaryCase
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class TerminationRecordSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.get_full_name', read_only=True)
    termination_type_display = serializers.CharField(source='get_termination_type_display', read_only=True)
    
    class Meta:
        model = TerminationRecord
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


# ==================== COMPLIANCE & GOVERNANCE ====================

class HRCompliancePolicySerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source='owner.get_full_name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = HRCompliancePolicy
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class EmployeeHandbookSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployeeHandbook
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class HandbookAcknowledgementSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.get_full_name', read_only=True)
    handbook_title = serializers.CharField(source='handbook.title', read_only=True)
    
    class Meta:
        model = HandbookAcknowledgement
        fields = '__all__'
        read_only_fields = ['id', 'acknowledged_at']


class ComplianceCalendarSerializer(serializers.ModelSerializer):
    risk_area_display = serializers.CharField(source='get_risk_area_display', read_only=True)
    frequency_display = serializers.CharField(source='get_frequency_display', read_only=True)
    owner_role_display = serializers.CharField(source='get_owner_role_display', read_only=True)
    
    class Meta:
        model = ComplianceCalendar
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class EqualOpportunityPolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = EqualOpportunityPolicy
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class SexualHarassmentPolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = SexualHarassmentPolicy
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


# ==================== DOCUMENTS & PRIVACY ====================

class EmployeeDocumentSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.get_full_name', read_only=True)
    document_type_display = serializers.CharField(source='get_document_type_display', read_only=True)
    
    class Meta:
        model = EmployeeDocument
        fields = '__all__'
        read_only_fields = ['id', 'uploaded_at', 'last_accessed_at']


class HRDataAccessLogSerializer(serializers.ModelSerializer):
    accessed_by_name = serializers.CharField(source='accessed_by.get_full_name', read_only=True, allow_null=True)
    access_type_display = serializers.CharField(source='get_access_type_display', read_only=True)
    
    class Meta:
        model = HRDataAccessLog
        fields = '__all__'
        read_only_fields = ['id', 'access_timestamp']


class DataProtectionConsentSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.get_full_name', read_only=True)
    consent_type_display = serializers.CharField(source='get_consent_type_display', read_only=True)
    
    class Meta:
        model = DataProtectionConsent
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


# ==================== DASHBOARD SERIALIZERS ====================

class ComplianceDashboardSerializer(serializers.Serializer):
    """Dashboard summary serializer"""
    period = serializers.CharField()
    active_employees = serializers.IntegerField()
    pending_leave_applications = serializers.IntegerField()
    overdue_remittances = serializers.IntegerField()
    upcoming_remittances = serializers.IntegerField()
    open_disciplinary_cases = serializers.IntegerField()
    overdue_corrective_actions = serializers.IntegerField()
    work_injuries_this_month = serializers.IntegerField()
    last_safety_audit_days_ago = serializers.IntegerField(allow_null=True)


class EmployeeSelfServiceSerializer(serializers.Serializer):
    """Employee self-service dashboard"""
    employee = EmployeeRecordListSerializer()
    latest_payslips = PayslipSummarySerializer(many=True)
    leave_balance = LeaveBalanceSerializer()
    pending_leave_applications = LeaveApplicationSerializer(many=True)
    upcoming_shifts = ShiftRosterSerializer(many=True)





