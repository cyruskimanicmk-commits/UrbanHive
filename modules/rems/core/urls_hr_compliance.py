"""
URL Configuration for HR Compliance API
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from modules.rems.core.views.hr_compliance import (
    EmployeeRecordViewSet,
    EmploymentContractViewSet,
    OnboardingChecklistViewSet,
    TimeAndAttendanceRecordViewSet,
    ShiftRosterViewSet,
    LeaveApplicationViewSet,
    LeaveBalanceViewSet,
    WageOrderViewSet,
    StatutoryDeductionRateViewSet,
    PayslipViewSet,
    StatutoryRemittanceViewSet,
    SafetyHealthAuditViewSet,
    CorrectiveActionViewSet,
    WorkInjuryIncidentViewSet,
    DisciplinaryCaseViewSet,
    TerminationRecordViewSet,
    HRCompliancePolicyViewSet,
    EmployeeHandbookViewSet,
    HandbookAcknowledgementViewSet,
    ComplianceCalendarViewSet,
    EmployeeDocumentViewSet,
    HRDataAccessLogViewSet,
    DataProtectionConsentViewSet,
    ComplianceDashboardViewSet,
)

# Create router
router = DefaultRouter()

# Employee Management
router.register(r'employees', EmployeeRecordViewSet, basename='employee')
router.register(r'contracts', EmploymentContractViewSet, basename='contract')
router.register(r'onboarding', OnboardingChecklistViewSet, basename='onboarding')

# Time & Attendance
router.register(r'attendance', TimeAndAttendanceRecordViewSet, basename='attendance')
router.register(r'shifts', ShiftRosterViewSet, basename='shift')

# Leave Management
router.register(r'leave/applications', LeaveApplicationViewSet, basename='leave-application')
router.register(r'leave/balances', LeaveBalanceViewSet, basename='leave-balance')

# Payroll
router.register(r'payroll/wage-orders', WageOrderViewSet, basename='wage-order')
router.register(r'payroll/statutory-rates', StatutoryDeductionRateViewSet, basename='statutory-rate')
router.register(r'payroll/payslips', PayslipViewSet, basename='payslip')
router.register(r'payroll/remittances', StatutoryRemittanceViewSet, basename='remittance')

# Safety & Health
router.register(r'safety/audits', SafetyHealthAuditViewSet, basename='safety-audit')
router.register(r'safety/corrective-actions', CorrectiveActionViewSet, basename='corrective-action')
router.register(r'safety/incidents', WorkInjuryIncidentViewSet, basename='work-incident')

# Discipline & Termination
router.register(r'discipline/cases', DisciplinaryCaseViewSet, basename='disciplinary-case')
router.register(r'terminations', TerminationRecordViewSet, basename='termination')

# Compliance & Governance
router.register(r'compliance/policies', HRCompliancePolicyViewSet, basename='hr-policy')
router.register(r'compliance/handbooks', EmployeeHandbookViewSet, basename='handbook')
router.register(r'compliance/acknowledgements', HandbookAcknowledgementViewSet, basename='acknowledgement')
router.register(r'compliance/calendar', ComplianceCalendarViewSet, basename='compliance-calendar')
router.register(r'compliance/dashboard', ComplianceDashboardViewSet, basename='compliance-dashboard')

# Documents & Privacy
router.register(r'documents', EmployeeDocumentViewSet, basename='employee-document')
router.register(r'audit/access-logs', HRDataAccessLogViewSet, basename='access-log')
router.register(r'privacy/consents', DataProtectionConsentViewSet, basename='data-consent')

urlpatterns = [
    path('', include(router.urls)),
]





