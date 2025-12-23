"""
API ViewSets for HR Compliance
"""

from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from django.db.models import Q, Count, Sum
from datetime import timedelta, date
from decimal import Decimal

from modules.rems.core.models import (
    EmployeeRecord, EmploymentContract, OnboardingChecklist,
    TimeAndAttendanceRecord, ShiftRoster, LeaveApplication, LeaveBalance,
    WageOrder, StatutoryDeductionRate, Payslip, StatutoryRemittance,
    SafetyHealthAudit, CorrectiveAction, WorkInjuryIncident,
    DisciplinaryCase, TerminationRecord,
    HRCompliancePolicy, EmployeeHandbook, HandbookAcknowledgement,
    ComplianceCalendar, EmployeeDocument, HRDataAccessLog,
    DataProtectionConsent,
)

from modules.rems.core.serializers.hr_compliance import (
    EmployeeRecordSerializer, EmployeeRecordListSerializer,
    EmploymentContractSerializer, OnboardingChecklistSerializer,
    TimeAndAttendanceRecordSerializer, ShiftRosterSerializer,
    LeaveApplicationSerializer, LeaveBalanceSerializer,
    WageOrderSerializer, StatutoryDeductionRateSerializer,
    PayslipSerializer, PayslipSummarySerializer, StatutoryRemittanceSerializer,
    SafetyHealthAuditSerializer, CorrectiveActionSerializer,
    WorkInjuryIncidentSerializer, DisciplinaryCaseSerializer,
    TerminationRecordSerializer, HRCompliancePolicySerializer,
    EmployeeHandbookSerializer, HandbookAcknowledgementSerializer,
    ComplianceCalendarSerializer, EmployeeDocumentSerializer,
    HRDataAccessLogSerializer, DataProtectionConsentSerializer,
    ComplianceDashboardSerializer, EmployeeSelfServiceSerializer,
)


# ==================== EMPLOYEE MANAGEMENT ====================

class EmployeeRecordViewSet(viewsets.ModelViewSet):
    """
    Employee Records CRUD
    Supports filtering by department, employment_status, employment_type
    """
    queryset = EmployeeRecord.objects.filter(is_deleted=False)
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['department', 'employment_status', 'employment_type', 'branch']
    search_fields = ['staff_number', 'first_name', 'last_name', 'email', 'job_title']
    ordering_fields = ['staff_number', 'date_of_joining', 'last_name']
    ordering = ['staff_number']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return EmployeeRecordListSerializer
        return EmployeeRecordSerializer
    
    @action(detail=True, methods=['post'])
    def complete_onboarding(self, request, pk=None):
        """Mark onboarding as complete"""
        employee = self.get_object()
        checklist = OnboardingChecklist.objects.filter(employee=employee).first()
        
        if not checklist:
            return Response(
                {'error': 'Onboarding checklist not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if checklist.check_completion():
            checklist.onboarding_complete = True
            checklist.onboarding_completed_at = timezone.now()
            checklist.onboarding_completed_by = request.user
            checklist.save()
            
            return Response({
                'message': 'Onboarding completed successfully',
                'checklist': OnboardingChecklistSerializer(checklist).data
            })
        else:
            return Response(
                {'error': 'Not all onboarding items are complete'},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['get'])
    def self_service_dashboard(self, request, pk=None):
        """Employee self-service dashboard data"""
        employee = self.get_object()
        
        # Check if requesting user is the employee
        if request.user != employee.user and not request.user.is_staff:
            return Response(
                {'error': 'Unauthorized'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Get latest payslips
        latest_payslips = Payslip.objects.filter(
            employee=employee,
            status='PAID'
        ).order_by('-period_year', '-period_month')[:3]
        
        # Get leave balance
        current_year = timezone.now().year
        leave_balance, _ = LeaveBalance.objects.get_or_create(
            employee=employee,
            year=current_year
        )
        
        # Get pending leave applications
        pending_leaves = LeaveApplication.objects.filter(
            employee=employee,
            status='PENDING'
        )
        
        # Get upcoming shifts
        upcoming_shifts = ShiftRoster.objects.filter(
            employee=employee,
            date__gte=timezone.now().date(),
            published=True
        ).order_by('date')[:7]
        
        data = {
            'employee': EmployeeRecordListSerializer(employee).data,
            'latest_payslips': PayslipSummarySerializer(latest_payslips, many=True).data,
            'leave_balance': LeaveBalanceSerializer(leave_balance).data,
            'pending_leave_applications': LeaveApplicationSerializer(pending_leaves, many=True).data,
            'upcoming_shifts': ShiftRosterSerializer(upcoming_shifts, many=True).data,
        }
        
        return Response(EmployeeSelfServiceSerializer(data).data)


class EmploymentContractViewSet(viewsets.ModelViewSet):
    """Employment Contracts management"""
    queryset = EmploymentContract.objects.all()
    serializer_class = EmploymentContractSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['employee', 'contract_type', 'status']
    
    @action(detail=True, methods=['post'])
    def sign_contract(self, request, pk=None):
        """Sign employment contract (employee or employer)"""
        contract = self.get_object()
        signature_type = request.data.get('signature_type')  # 'employee' or 'employer'
        
        if signature_type == 'employee':
            contract.employee_signed_at = timezone.now()
            contract.status = 'SIGNED'
        elif signature_type == 'employer':
            contract.employer_signed_at = timezone.now()
            if contract.employee_signed_at:
                contract.status = 'SIGNED'
        else:
            return Response(
                {'error': 'Invalid signature_type. Must be "employee" or "employer"'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        contract.save()
        return Response(EmploymentContractSerializer(contract).data)


class OnboardingChecklistViewSet(viewsets.ModelViewSet):
    """Onboarding Checklist management"""
    queryset = OnboardingChecklist.objects.all()
    serializer_class = OnboardingChecklistSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['employee', 'onboarding_complete']


# ==================== TIME & ATTENDANCE ====================

class TimeAndAttendanceRecordViewSet(viewsets.ModelViewSet):
    """Time and Attendance Records"""
    queryset = TimeAndAttendanceRecord.objects.all()
    serializer_class = TimeAndAttendanceRecordSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['employee', 'date', 'status']
    
    @action(detail=False, methods=['post'])
    def clock_in(self, request):
        """Clock in for the day"""
        employee_id = request.data.get('employee_id')
        
        try:
            employee = EmployeeRecord.objects.get(id=employee_id)
        except EmployeeRecord.DoesNotExist:
            return Response(
                {'error': 'Employee not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check if already clocked in today
        today = timezone.now().date()
        existing = TimeAndAttendanceRecord.objects.filter(
            employee=employee,
            date=today
        ).first()
        
        if existing:
            return Response(
                {'error': 'Already clocked in today'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        record = TimeAndAttendanceRecord.objects.create(
            employee=employee,
            date=today,
            status='PRESENT',
            clock_in_time=timezone.now().time(),
            created_by=request.user
        )
        
        return Response(TimeAndAttendanceRecordSerializer(record).data)
    
    @action(detail=True, methods=['post'])
    def clock_out(self, request, pk=None):
        """Clock out for the day"""
        record = self.get_object()
        
        if record.clock_out_time:
            return Response(
                {'error': 'Already clocked out'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        record.clock_out_time = timezone.now().time()
        
        # Calculate hours worked (simplified)
        from datetime import datetime
        clock_in = datetime.combine(record.date, record.clock_in_time)
        clock_out = datetime.combine(record.date, record.clock_out_time)
        hours = (clock_out - clock_in).total_seconds() / 3600
        
        record.normal_hours_worked = Decimal(str(min(hours, 8)))
        record.overtime_hours = Decimal(str(max(0, hours - 8)))
        record.save()
        
        return Response(TimeAndAttendanceRecordSerializer(record).data)


class ShiftRosterViewSet(viewsets.ModelViewSet):
    """Shift Roster management"""
    queryset = ShiftRoster.objects.all()
    serializer_class = ShiftRosterSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['employee', 'date', 'shift_type', 'published']
    
    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        """Publish shift roster"""
        roster = self.get_object()
        roster.published = True
        roster.published_at = timezone.now()
        roster.published_by = request.user
        roster.save()
        
        return Response(ShiftRosterSerializer(roster).data)


class LeaveApplicationViewSet(viewsets.ModelViewSet):
    """Leave Application management"""
    queryset = LeaveApplication.objects.all()
    serializer_class = LeaveApplicationSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['employee', 'leave_type', 'status']
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve leave application"""
        leave_app = self.get_object()
        
        if leave_app.status != 'PENDING':
            return Response(
                {'error': 'Leave application is not pending'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        leave_app.status = 'APPROVED'
        leave_app.approved_by = request.user
        leave_app.approved_at = timezone.now()
        leave_app.approval_notes = request.data.get('notes', '')
        leave_app.save()
        
        # Update leave balance
        leave_balance = LeaveBalance.objects.filter(
            employee=leave_app.employee,
            year=leave_app.start_date.year
        ).first()
        
        if leave_balance:
            if leave_app.leave_type == 'ANNUAL':
                leave_balance.annual_leave_used += Decimal(str(leave_app.total_days))
            elif leave_app.leave_type == 'SICK':
                leave_balance.sick_leave_used += Decimal(str(leave_app.total_days))
            leave_balance.update_balance()
        
        return Response(LeaveApplicationSerializer(leave_app).data)
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject leave application"""
        leave_app = self.get_object()
        
        if leave_app.status != 'PENDING':
            return Response(
                {'error': 'Leave application is not pending'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        leave_app.status = 'REJECTED'
        leave_app.approved_by = request.user
        leave_app.approved_at = timezone.now()
        leave_app.rejection_reason = request.data.get('reason', '')
        leave_app.save()
        
        return Response(LeaveApplicationSerializer(leave_app).data)


class LeaveBalanceViewSet(viewsets.ReadOnlyModelViewSet):
    """Leave Balance (read-only, updated by system)"""
    queryset = LeaveBalance.objects.all()
    serializer_class = LeaveBalanceSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['employee', 'year']


# ==================== PAYROLL ====================

class WageOrderViewSet(viewsets.ModelViewSet):
    """Kenya Wage Orders"""
    queryset = WageOrder.objects.all()
    serializer_class = WageOrderSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['is_active']


class StatutoryDeductionRateViewSet(viewsets.ModelViewSet):
    """Statutory Deduction Rates"""
    queryset = StatutoryDeductionRate.objects.all()
    serializer_class = StatutoryDeductionRateSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['deduction_type', 'is_active']


class PayslipViewSet(viewsets.ModelViewSet):
    """Payslip management"""
    queryset = Payslip.objects.all()
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['employee', 'period_year', 'period_month', 'status']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return PayslipSummarySerializer
        return PayslipSerializer
    
    @action(detail=True, methods=['post'])
    def lock(self, request, pk=None):
        """Lock payslip to make it immutable"""
        payslip = self.get_object()
        
        if payslip.is_locked:
            return Response(
                {'error': 'Payslip is already locked'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        payslip.lock()
        return Response(PayslipSerializer(payslip).data)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve payslip (Finance only)"""
        payslip = self.get_object()
        
        if payslip.status != 'DRAFT':
            return Response(
                {'error': 'Payslip must be in DRAFT status'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        payslip.status = 'APPROVED'
        payslip.approved_by = request.user
        payslip.approved_at = timezone.now()
        payslip.save()
        
        return Response(PayslipSerializer(payslip).data)


class StatutoryRemittanceViewSet(viewsets.ModelViewSet):
    """Statutory Remittance tracking"""
    queryset = StatutoryRemittance.objects.all()
    serializer_class = StatutoryRemittanceSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['remittance_type', 'period_year', 'period_month', 'status', 'is_late']
    
    @action(detail=True, methods=['post'])
    def mark_paid(self, request, pk=None):
        """Mark remittance as paid"""
        remittance = self.get_object()
        
        remittance.status = 'PAID'
        remittance.payment_date = request.data.get('payment_date', timezone.now().date())
        remittance.payment_reference = request.data.get('payment_reference', '')
        remittance.save()
        
        return Response(StatutoryRemittanceSerializer(remittance).data)
    
    @action(detail=True, methods=['post'])
    def mark_filed(self, request, pk=None):
        """Mark remittance as filed"""
        remittance = self.get_object()
        
        remittance.status = 'FILED'
        remittance.filed_date = request.data.get('filed_date', timezone.now().date())
        remittance.filing_reference = request.data.get('filing_reference', '')
        remittance.save()
        
        return Response(StatutoryRemittanceSerializer(remittance).data)


# ==================== SAFETY & HEALTH ====================

class SafetyHealthAuditViewSet(viewsets.ModelViewSet):
    """Safety & Health Audit management"""
    queryset = SafetyHealthAudit.objects.all()
    serializer_class = SafetyHealthAuditSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['audit_type', 'status']


class CorrectiveActionViewSet(viewsets.ModelViewSet):
    """Corrective Action tracking"""
    queryset = CorrectiveAction.objects.all()
    serializer_class = CorrectiveActionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['audit', 'status', 'priority', 'responsible_person']
    
    @action(detail=True, methods=['post'])
    def mark_completed(self, request, pk=None):
        """Mark corrective action as completed"""
        action = self.get_object()
        
        action.status = 'COMPLETED'
        action.actual_completion_date = timezone.now().date()
        action.completion_notes = request.data.get('notes', '')
        action.save()
        
        return Response(CorrectiveActionSerializer(action).data)


class WorkInjuryIncidentViewSet(viewsets.ModelViewSet):
    """Work Injury Incident management"""
    queryset = WorkInjuryIncident.objects.all()
    serializer_class = WorkInjuryIncidentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['employee', 'incident_type', 'severity', 'status']


# ==================== DISCIPLINE ====================

class DisciplinaryCaseViewSet(viewsets.ModelViewSet):
    """Disciplinary Case management"""
    queryset = DisciplinaryCase.objects.all()
    serializer_class = DisciplinaryCaseSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['employee', 'allegation_type', 'status', 'decision']
    
    @action(detail=True, methods=['post'])
    def record_decision(self, request, pk=None):
        """Record disciplinary decision"""
        case = self.get_object()
        
        case.decision = request.data.get('decision')
        case.decision_date = timezone.now().date()
        case.decision_rationale = request.data.get('rationale', '')
        case.decided_by = request.user
        case.status = 'CLOSED'
        case.save()
        
        return Response(DisciplinaryCaseSerializer(case).data)


class TerminationRecordViewSet(viewsets.ModelViewSet):
    """Termination Record management"""
    queryset = TerminationRecord.objects.all()
    serializer_class = TerminationRecordSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['employee', 'termination_type']


# ==================== COMPLIANCE & DASHBOARD ====================

class ComplianceCalendarViewSet(viewsets.ModelViewSet):
    """Compliance Calendar"""
    queryset = ComplianceCalendar.objects.filter(is_active=True)
    serializer_class = ComplianceCalendarSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['risk_area', 'frequency', 'owner_role']


class HRCompliancePolicyViewSet(viewsets.ModelViewSet):
    """HR Compliance Policies"""
    queryset = HRCompliancePolicy.objects.all()
    serializer_class = HRCompliancePolicySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'owner']


class EmployeeHandbookViewSet(viewsets.ModelViewSet):
    """Employee Handbooks"""
    queryset = EmployeeHandbook.objects.all()
    serializer_class = EmployeeHandbookSerializer
    permission_classes = [IsAuthenticated]


class HandbookAcknowledgementViewSet(viewsets.ModelViewSet):
    """Handbook Acknowledgements"""
    queryset = HandbookAcknowledgement.objects.all()
    serializer_class = HandbookAcknowledgementSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['employee', 'handbook']


class EmployeeDocumentViewSet(viewsets.ModelViewSet):
    """Employee Document management"""
    queryset = EmployeeDocument.objects.filter(is_deleted=False)
    serializer_class = EmployeeDocumentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['employee', 'document_type']


class HRDataAccessLogViewSet(viewsets.ReadOnlyModelViewSet):
    """HR Data Access Log (read-only audit trail)"""
    queryset = HRDataAccessLog.objects.all()
    serializer_class = HRDataAccessLogSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['accessed_by', 'access_type', 'employee']


class DataProtectionConsentViewSet(viewsets.ModelViewSet):
    """Data Protection Consent"""
    queryset = DataProtectionConsent.objects.all()
    serializer_class = DataProtectionConsentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['employee', 'consent_type', 'consent_given']


# ==================== DASHBOARD & REPORTS ====================

class ComplianceDashboardViewSet(viewsets.ViewSet):
    """Compliance Dashboard API"""
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get compliance dashboard summary"""
        today = timezone.now().date()
        current_month = today.month
        current_year = today.year
        
        # Calculate metrics
        active_employees = EmployeeRecord.objects.filter(
            employment_status__in=['PERMANENT', 'PROBATION', 'CONTRACT'],
            is_deleted=False
        ).count()
        
        pending_leaves = LeaveApplication.objects.filter(status='PENDING').count()
        
        overdue_remittances = StatutoryRemittance.objects.filter(
            status='PENDING',
            due_date__lt=today
        ).count()
        
        upcoming_remittances = StatutoryRemittance.objects.filter(
            status='PENDING',
            due_date__gte=today,
            due_date__lte=today + timedelta(days=7)
        ).count()
        
        open_cases = DisciplinaryCase.objects.filter(
            status__in=['OPEN', 'INVESTIGATION', 'HEARING', 'DECISION']
        ).count()
        
        overdue_actions = CorrectiveAction.objects.filter(
            status__in=['OPEN', 'IN_PROGRESS'],
            target_completion_date__lt=today
        ).count()
        
        injuries_this_month = WorkInjuryIncident.objects.filter(
            incident_date__month=current_month,
            incident_date__year=current_year
        ).count()
        
        # Last safety audit
        last_audit = SafetyHealthAudit.objects.filter(
            audit_type='ANNUAL',
            status__in=['COMPLETED', 'CLOSED']
        ).order_by('-audit_date').first()
        
        last_audit_days = None
        if last_audit:
            last_audit_days = (today - last_audit.audit_date).days
        
        data = {
            'period': f"{current_month}/{current_year}",
            'active_employees': active_employees,
            'pending_leave_applications': pending_leaves,
            'overdue_remittances': overdue_remittances,
            'upcoming_remittances': upcoming_remittances,
            'open_disciplinary_cases': open_cases,
            'overdue_corrective_actions': overdue_actions,
            'work_injuries_this_month': injuries_this_month,
            'last_safety_audit_days_ago': last_audit_days,
        }
        
        return Response(ComplianceDashboardSerializer(data).data)
    
    @action(detail=False, methods=['get'])
    def overdue_items(self, request):
        """Get all overdue compliance items"""
        today = timezone.now().date()
        
        overdue_remittances = StatutoryRemittance.objects.filter(
            status='PENDING',
            due_date__lt=today
        )
        
        overdue_actions = CorrectiveAction.objects.filter(
            status__in=['OPEN', 'IN_PROGRESS'],
            target_completion_date__lt=today
        )
        
        return Response({
            'remittances': StatutoryRemittanceSerializer(overdue_remittances, many=True).data,
            'corrective_actions': CorrectiveActionSerializer(overdue_actions, many=True).data,
        })





