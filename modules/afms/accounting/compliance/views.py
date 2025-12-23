"""
Views for compliance dashboard and reporting
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, permission_required
from django.utils import timezone
from django.db.models import Count, Sum, Q
from datetime import timedelta, date
from .models import *


@login_required
def compliance_dashboard(request):
    """
    Main compliance dashboard with key metrics and alerts
    """
    today = timezone.now().date()
    thirty_days = today + timedelta(days=30)
    
    # Overdue tasks
    overdue_tasks = ComplianceTaskExecution.objects.filter(
        due_date__lt=today,
        status__in=['PENDING', 'IN_PROGRESS']
    ).count()
    
    # Tasks due in next 30 days
    upcoming_tasks = ComplianceTaskExecution.objects.filter(
        due_date__gte=today,
        due_date__lte=thirty_days,
        status__in=['PENDING', 'IN_PROGRESS']
    ).count()
    
    # High risk obligations
    high_risk_obligations = ComplianceObligation.objects.filter(
        risk_level__in=['HIGH', 'CRITICAL'],
        is_active=True
    ).count()
    
    # Governance alerts
    pending_beneficial_ownership = BeneficialOwnershipRegister.objects.filter(
        is_current=True,
        submitted_to_brs=False
    ).count()
    
    unfiled_director_changes = DirectorRegister.objects.filter(
        filed_with_brs=False
    ).count()
    
    # Licensing alerts
    expiring_permits = CountyBusinessPermit.objects.filter(
        is_active=True,
        expiry_date__lte=thirty_days,
        renewed=False
    ).count()
    
    expiring_earb = EstateAgentRegistration.objects.filter(
        is_current=True,
        expiry_date__lte=thirty_days
    ).count()
    
    # Land acquisition pipeline
    active_due_diligence = LandAcquisitionDueDiligence.objects.filter(
        status__in=['INITIATED', 'IN_PROGRESS', 'LEGAL_REVIEW', 'FINANCE_REVIEW', 'OPS_REVIEW']
    ).count()
    
    pending_lcb_consent = LandAcquisitionDueDiligence.objects.filter(
        lcb_consent_required=True,
        lcb_consent_obtained=False
    ).count()
    
    # Subdivision projects
    active_subdivisions = SubdivisionProject.objects.filter(
        status__in=['FEASIBILITY', 'COUNTY_APPLICATION', 'NEMA_APPROVAL', 'SURVEY_INSTRUCTIONS']
    ).count()
    
    # Tax compliance
    overdue_tax = TaxComplianceRegister.objects.filter(
        Q(filing_due_date__lt=today, filed=False) | Q(payment_due_date__lt=today, paid=False)
    ).count()
    
    # Payroll compliance
    pending_paye = PAYERemittance.objects.filter(
        due_date__lte=today,
        Q(filed_on_itax=False) | Q(payment_made=False)
    ).count()
    
    # AML/CFT
    pending_cdd = CustomerDueDiligence.objects.filter(
        cdd_approved=False
    ).count()
    
    open_sars = SuspiciousActivityReport.objects.filter(
        status__in=['IDENTIFIED', 'UNDER_REVIEW', 'ESCALATED']
    ).count()
    
    # Data protection
    unresolved_breaches = DataBreachIncident.objects.filter(
        remediation_completed=False
    ).count()
    
    # Workplace safety
    open_incidents = SafetyIncident.objects.filter(
        investigation_completed=False
    ).count()
    
    # Recent activity
    recent_tasks = ComplianceTaskExecution.objects.filter(
        status='COMPLETED',
        completed_date__gte=today - timedelta(days=7)
    ).order_by('-completed_date')[:10]
    
    context = {
        'overdue_tasks': overdue_tasks,
        'upcoming_tasks': upcoming_tasks,
        'high_risk_obligations': high_risk_obligations,
        'pending_beneficial_ownership': pending_beneficial_ownership,
        'unfiled_director_changes': unfiled_director_changes,
        'expiring_permits': expiring_permits,
        'expiring_earb': expiring_earb,
        'active_due_diligence': active_due_diligence,
        'pending_lcb_consent': pending_lcb_consent,
        'active_subdivisions': active_subdivisions,
        'overdue_tax': overdue_tax,
        'pending_paye': pending_paye,
        'pending_cdd': pending_cdd,
        'open_sars': open_sars,
        'unresolved_breaches': unresolved_breaches,
        'open_incidents': open_incidents,
        'recent_tasks': recent_tasks,
    }
    
    return render(request, 'compliance/dashboard.html', context)


@login_required
def compliance_calendar_view(request):
    """
    Calendar view of all compliance deadlines
    """
    today = timezone.now().date()
    
    # Get calendar entries for next 90 days
    upcoming_deadlines = ComplianceCalendar.objects.filter(
        due_date__gte=today,
        due_date__lte=today + timedelta(days=90),
        completed=False
    ).order_by('due_date')
    
    # Group by month
    deadlines_by_month = {}
    for deadline in upcoming_deadlines:
        month_key = deadline.due_date.strftime('%B %Y')
        if month_key not in deadlines_by_month:
            deadlines_by_month[month_key] = []
        deadlines_by_month[month_key].append(deadline)
    
    context = {
        'deadlines_by_month': deadlines_by_month,
    }
    
    return render(request, 'compliance/calendar.html', context)


@login_required
def governance_overview(request):
    """
    Governance and company law compliance overview
    """
    company_register = CompanyRegister.objects.first()
    active_directors = DirectorRegister.objects.filter(status='ACTIVE')
    shareholders = ShareholderRegister.objects.filter(transferred=False)
    beneficial_owners = BeneficialOwnershipRegister.objects.filter(is_current=True)
    recent_board_meetings = BoardMeeting.objects.all()[:5]
    recent_decisions = DecisionLog.objects.all()[:10]
    annual_returns = AnnualReturn.objects.all()[:5]
    
    context = {
        'company_register': company_register,
        'active_directors': active_directors,
        'shareholders': shareholders,
        'beneficial_owners': beneficial_owners,
        'recent_board_meetings': recent_board_meetings,
        'recent_decisions': recent_decisions,
        'annual_returns': annual_returns,
    }
    
    return render(request, 'compliance/governance_overview.html', context)


@login_required
def licensing_overview(request):
    """
    Licensing and permits overview
    """
    licensing_matrix = LicensingMatrix.objects.filter(is_active=True)
    earb_registrations = EstateAgentRegistration.objects.filter(is_current=True)
    nca_registrations = NCARegistration.objects.filter(is_active=True)
    county_permits = CountyBusinessPermit.objects.filter(is_active=True)
    
    # Expiring soon
    today = timezone.now().date()
    thirty_days = today + timedelta(days=30)
    
    expiring_earb = earb_registrations.filter(expiry_date__lte=thirty_days)
    expiring_permits = county_permits.filter(expiry_date__lte=thirty_days, renewed=False)
    
    context = {
        'licensing_matrix': licensing_matrix,
        'earb_registrations': earb_registrations,
        'nca_registrations': nca_registrations,
        'county_permits': county_permits,
        'expiring_earb': expiring_earb,
        'expiring_permits': expiring_permits,
    }
    
    return render(request, 'compliance/licensing_overview.html', context)


@login_required
def land_acquisition_pipeline(request):
    """
    Land acquisition due diligence pipeline
    """
    pipeline = LandAcquisitionDueDiligence.objects.all().order_by('-created_at')
    
    # Group by status
    by_status = {}
    for item in pipeline:
        status = item.get_status_display()
        if status not in by_status:
            by_status[status] = []
        by_status[status].append(item)
    
    context = {
        'pipeline': pipeline,
        'by_status': by_status,
    }
    
    return render(request, 'compliance/land_acquisition_pipeline.html', context)


@login_required
def tax_compliance_overview(request):
    """
    Tax compliance overview
    """
    current_year = timezone.now().year
    
    tax_register = TaxComplianceRegister.objects.filter(
        financial_year=current_year
    ).order_by('-tax_period')
    
    vat_registration = VATRegistration.objects.filter(is_active=True).first()
    cgt_transactions = CapitalGainsTaxTransaction.objects.all()[:10]
    
    # Overdue items
    today = timezone.now().date()
    overdue = tax_register.filter(
        Q(filing_due_date__lt=today, filed=False) | Q(payment_due_date__lt=today, paid=False)
    )
    
    context = {
        'tax_register': tax_register,
        'vat_registration': vat_registration,
        'cgt_transactions': cgt_transactions,
        'overdue': overdue,
    }
    
    return render(request, 'compliance/tax_overview.html', context)


@login_required
def payroll_compliance_overview(request):
    """
    Payroll compliance overview
    """
    recent_payrolls = PayrollPeriod.objects.all()[:12]
    
    pending_remittances = []
    today = timezone.now().date()
    
    for payroll in recent_payrolls:
        remittances = []
        try:
            paye = payroll.paye_remittance
            if not (paye.filed_on_itax and paye.payment_made):
                remittances.append(('PAYE', paye))
        except:
            pass
        
        try:
            ahl = payroll.ahl_remittance
            if not (ahl.filed_on_itax and ahl.payment_made):
                remittances.append(('AHL', ahl))
        except:
            pass
        
        try:
            shif = payroll.shif_remittance
            if not (shif.filed and shif.payment_made):
                remittances.append(('SHIF', shif))
        except:
            pass
        
        if remittances:
            pending_remittances.append((payroll, remittances))
    
    context = {
        'recent_payrolls': recent_payrolls,
        'pending_remittances': pending_remittances,
    }
    
    return render(request, 'compliance/payroll_overview.html', context)


@login_required
def compliance_register_view(request):
    """
    View of all compliance obligations
    """
    obligations = ComplianceObligation.objects.filter(is_active=True).order_by('next_due_date')
    
    # Group by regulator
    by_regulator = {}
    for obligation in obligations:
        regulator = obligation.get_regulator_display()
        if regulator not in by_regulator:
            by_regulator[regulator] = []
        by_regulator[regulator].append(obligation)
    
    context = {
        'obligations': obligations,
        'by_regulator': by_regulator,
    }
    
    return render(request, 'compliance/register.html', context)


@login_required
def audit_folders_view(request):
    """
    Audit-ready folder structure
    """
    folders = AuditFolder.objects.filter(is_active=True).order_by('regulator', 'folder_name')
    
    # Group by regulator
    by_regulator = {}
    for folder in folders:
        regulator = folder.get_regulator_display()
        if regulator not in by_regulator:
            by_regulator[regulator] = []
        by_regulator[regulator].append(folder)
    
    context = {
        'folders': folders,
        'by_regulator': by_regulator,
    }
    
    return render(request, 'compliance/audit_folders.html', context)





