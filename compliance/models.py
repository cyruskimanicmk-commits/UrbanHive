"""
Comprehensive Compliance and Governance Models
Covers all 13 compliance areas for real estate operations in Kenya
"""

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from datetime import timedelta


# ============================================================================
# 1. GOVERNANCE AND COMPANY LAW COMPLIANCE
# ============================================================================

class CompanyRegister(models.Model):
    """
    Company registration pack and governance documents
    """
    certificate_of_incorporation = models.FileField(upload_to='compliance/governance/coi/')
    incorporation_date = models.DateField()
    company_registration_number = models.CharField(max_length=50, unique=True)
    
    # Current status documents
    cr12_report = models.FileField(upload_to='compliance/governance/cr12/', blank=True, null=True)
    cr12_date = models.DateField(blank=True, null=True)
    
    company_constitution = models.FileField(upload_to='compliance/governance/constitution/')
    constitution_version = models.CharField(max_length=20, default='1.0')
    constitution_effective_date = models.DateField()
    
    registered_office_address = models.TextField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='company_register_updates')
    
    class Meta:
        verbose_name = 'Company Register Pack'
        verbose_name_plural = 'Company Register Packs'
    
    def __str__(self):
        return f"Company Register - {self.company_registration_number}"


class DirectorRegister(models.Model):
    """
    Register of company directors with statutory filing tracking
    """
    APPOINTMENT_STATUS = [
        ('ACTIVE', 'Active'),
        ('RESIGNED', 'Resigned'),
        ('REMOVED', 'Removed'),
        ('DECEASED', 'Deceased'),
    ]
    
    full_name = models.CharField(max_length=200)
    id_number = models.CharField(max_length=50)
    kra_pin = models.CharField(max_length=20, blank=True)
    
    appointment_date = models.DateField()
    resignation_date = models.DateField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=APPOINTMENT_STATUS, default='ACTIVE')
    
    # Statutory filing tracking
    filed_with_brs = models.BooleanField(default=False, verbose_name='Filed with Business Registration Service')
    filing_date = models.DateField(blank=True, null=True)
    filing_reference = models.CharField(max_length=100, blank=True)
    filing_document = models.FileField(upload_to='compliance/governance/directors/', blank=True, null=True)
    
    board_minutes_reference = models.CharField(max_length=100, blank=True, help_text='Reference to board resolution')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Director Register Entry'
        verbose_name_plural = 'Director Register'
        ordering = ['-appointment_date']
    
    def __str__(self):
        return f"{self.full_name} - {self.status}"


class ShareholderRegister(models.Model):
    """
    Register of shareholders and share transfers
    """
    SHAREHOLDER_TYPE = [
        ('INDIVIDUAL', 'Individual'),
        ('CORPORATE', 'Corporate Entity'),
        ('TRUST', 'Trust'),
    ]
    
    shareholder_name = models.CharField(max_length=200)
    shareholder_type = models.CharField(max_length=20, choices=SHAREHOLDER_TYPE)
    id_number = models.CharField(max_length=50, blank=True, help_text='ID or registration number')
    kra_pin = models.CharField(max_length=20, blank=True)
    
    number_of_shares = models.IntegerField(validators=[MinValueValidator(0)])
    share_class = models.CharField(max_length=50, default='ORDINARY')
    acquisition_date = models.DateField()
    acquisition_price_per_share = models.DecimalField(max_digits=12, decimal_places=2)
    
    # Transfer tracking
    transferred = models.BooleanField(default=False)
    transfer_date = models.DateField(blank=True, null=True)
    transfer_document = models.FileField(upload_to='compliance/governance/share_transfers/', blank=True, null=True)
    
    # Statutory filing
    filed_with_brs = models.BooleanField(default=False)
    filing_reference = models.CharField(max_length=100, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Shareholder Register Entry'
        verbose_name_plural = 'Shareholder Register'
        ordering = ['-number_of_shares']
    
    def __str__(self):
        return f"{self.shareholder_name} - {self.number_of_shares} shares"


class BeneficialOwnershipRegister(models.Model):
    """
    Beneficial ownership register with ongoing disclosure requirements
    """
    OWNERSHIP_TYPE = [
        ('DIRECT', 'Direct Ownership'),
        ('INDIRECT', 'Indirect Ownership'),
        ('CONTROL', 'Control Without Ownership'),
    ]
    
    beneficial_owner_name = models.CharField(max_length=200)
    id_passport_number = models.CharField(max_length=50)
    nationality = models.CharField(max_length=100)
    residential_address = models.TextField()
    
    ownership_type = models.CharField(max_length=20, choices=OWNERSHIP_TYPE)
    percentage_ownership = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(100)])
    nature_of_control = models.TextField(help_text='Describe how control is exercised')
    
    acquisition_date = models.DateField()
    
    # BRS submission tracking
    submitted_to_brs = models.BooleanField(default=False, verbose_name='Submitted to BRS')
    submission_date = models.DateField(blank=True, null=True)
    submission_reference = models.CharField(max_length=100, blank=True)
    submission_document = models.FileField(upload_to='compliance/governance/beneficial_ownership/', blank=True, null=True)
    
    # Change tracking
    is_current = models.BooleanField(default=True)
    change_date = models.DateField(blank=True, null=True)
    change_reason = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Beneficial Ownership Entry'
        verbose_name_plural = 'Beneficial Ownership Register'
        ordering = ['-percentage_ownership']
    
    def __str__(self):
        return f"{self.beneficial_owner_name} - {self.percentage_ownership}%"


class BoardMeeting(models.Model):
    """
    Board meeting minutes and resolutions
    """
    meeting_date = models.DateField()
    meeting_number = models.CharField(max_length=50, unique=True)
    location = models.CharField(max_length=200)
    
    attendees = models.TextField(help_text='List of directors present')
    absentees = models.TextField(blank=True, help_text='Directors absent')
    
    agenda = models.TextField()
    minutes_document = models.FileField(upload_to='compliance/governance/board_minutes/')
    resolutions_summary = models.TextField()
    
    approved_by_chair = models.BooleanField(default=False)
    chair_signature_date = models.DateField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Board Meeting'
        verbose_name_plural = 'Board Meetings'
        ordering = ['-meeting_date']
    
    def __str__(self):
        return f"Board Meeting {self.meeting_number} - {self.meeting_date}"


class ShareholderMeeting(models.Model):
    """
    Shareholder meeting records (AGM and EGM)
    """
    MEETING_TYPE = [
        ('AGM', 'Annual General Meeting'),
        ('EGM', 'Extraordinary General Meeting'),
    ]
    
    meeting_type = models.CharField(max_length=10, choices=MEETING_TYPE)
    meeting_date = models.DateField()
    meeting_number = models.CharField(max_length=50, unique=True)
    location = models.CharField(max_length=200)
    
    notice_document = models.FileField(upload_to='compliance/governance/shareholder_notices/')
    notice_date = models.DateField()
    
    attendance_list = models.FileField(upload_to='compliance/governance/shareholder_attendance/')
    minutes_document = models.FileField(upload_to='compliance/governance/shareholder_minutes/')
    
    resolutions_summary = models.TextField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Shareholder Meeting'
        verbose_name_plural = 'Shareholder Meetings'
        ordering = ['-meeting_date']
    
    def __str__(self):
        return f"{self.get_meeting_type_display()} - {self.meeting_date}"


class DecisionLog(models.Model):
    """
    Log of major business decisions with approvals
    """
    DECISION_TYPE = [
        ('FINANCIAL', 'Financial Transaction'),
        ('CONTRACTUAL', 'Contract Execution'),
        ('PROPERTY', 'Property Acquisition/Disposal'),
        ('STRATEGIC', 'Strategic Decision'),
        ('REGULATORY', 'Regulatory Filing'),
        ('OTHER', 'Other'),
    ]
    
    APPROVAL_STATUS = [
        ('PENDING', 'Pending Approval'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('IMPLEMENTED', 'Implemented'),
    ]
    
    decision_date = models.DateField()
    decision_type = models.CharField(max_length=20, choices=DECISION_TYPE)
    decision_title = models.CharField(max_length=200)
    decision_description = models.TextField()
    
    rationale = models.TextField(help_text='Business rationale and justification')
    
    # Financial impact
    estimated_value = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    financial_impact = models.TextField(blank=True)
    
    # Approval tracking
    approval_status = models.CharField(max_length=20, choices=APPROVAL_STATUS, default='PENDING')
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_decisions')
    approval_date = models.DateField(blank=True, null=True)
    approval_document = models.FileField(upload_to='compliance/governance/decision_approvals/', blank=True, null=True)
    
    # Implementation tracking
    implemented = models.BooleanField(default=False)
    implementation_date = models.DateField(blank=True, null=True)
    implementation_notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_decisions')
    
    class Meta:
        verbose_name = 'Decision Log Entry'
        verbose_name_plural = 'Decision Log'
        ordering = ['-decision_date']
    
    def __str__(self):
        return f"{self.decision_title} - {self.get_approval_status_display()}"


class AnnualReturn(models.Model):
    """
    Annual returns filed with Business Registration Service
    """
    financial_year_end = models.DateField()
    filing_due_date = models.DateField()
    filing_date = models.DateField(blank=True, null=True)
    
    filed = models.BooleanField(default=False)
    filing_reference = models.CharField(max_length=100, blank=True)
    filing_document = models.FileField(upload_to='compliance/governance/annual_returns/', blank=True, null=True)
    
    # eCitizen payment tracking
    ecitizen_receipt_number = models.CharField(max_length=100, blank=True)
    filing_fee_paid = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    payment_date = models.DateField(blank=True, null=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    filed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Annual Return Filing'
        verbose_name_plural = 'Annual Returns'
        ordering = ['-financial_year_end']
    
    def __str__(self):
        status = "Filed" if self.filed else "Pending"
        return f"Annual Return {self.financial_year_end.year} - {status}"


# ============================================================================
# 2. LICENSING AND PERMITS
# ============================================================================

class LicensingMatrix(models.Model):
    """
    Matrix mapping activities to regulators and required permits
    """
    ACTIVITY_TYPE = [
        ('ESTATE_AGENCY', 'Estate Agency'),
        ('PROPERTY_DEVELOPMENT', 'Property Development'),
        ('PROPERTY_MANAGEMENT', 'Property Management'),
        ('VALUATION', 'Valuation Services'),
        ('CONSTRUCTION', 'Construction'),
        ('MARKETING', 'Marketing and Advertising'),
        ('OTHER', 'Other Activity'),
    ]
    
    activity_name = models.CharField(max_length=200)
    activity_type = models.CharField(max_length=30, choices=ACTIVITY_TYPE)
    activity_description = models.TextField()
    
    regulator_name = models.CharField(max_length=200)
    regulator_contact = models.TextField()
    
    required_permit_licence = models.CharField(max_length=200)
    permit_type = models.CharField(max_length=100)
    legal_basis = models.TextField(help_text='Act, regulation, or legal requirement')
    
    # Go-live control
    activity_live = models.BooleanField(default=False)
    permit_verified = models.BooleanField(default=False)
    verification_date = models.DateField(blank=True, null=True)
    
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Licensing Matrix Entry'
        verbose_name_plural = 'Licensing Matrix'
    
    def __str__(self):
        return f"{self.activity_name} - {self.regulator_name}"


class EstateAgentRegistration(models.Model):
    """
    Estate agent practitioner registrations with EARB
    """
    REGISTRATION_TYPE = [
        ('FIRM', 'Firm Registration'),
        ('INDIVIDUAL', 'Individual Practitioner'),
    ]
    
    registration_type = models.CharField(max_length=20, choices=REGISTRATION_TYPE)
    practitioner_name = models.CharField(max_length=200)
    registration_number = models.CharField(max_length=100, unique=True)
    
    registration_date = models.DateField()
    expiry_date = models.DateField()
    
    practising_certificate = models.FileField(upload_to='compliance/licences/earb/')
    certificate_number = models.CharField(max_length=100)
    certificate_year = models.IntegerField()
    
    is_current = models.BooleanField(default=True)
    
    # Renewal tracking
    renewal_due_date = models.DateField()
    renewal_reminder_sent = models.BooleanField(default=False)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Estate Agent Registration'
        verbose_name_plural = 'Estate Agent Registrations (EARB)'
        ordering = ['-expiry_date']
    
    def __str__(self):
        return f"{self.practitioner_name} - {self.registration_number}"


class NCARegistration(models.Model):
    """
    National Construction Authority project and contractor registrations
    """
    REGISTRATION_TYPE = [
        ('PROJECT', 'Project Registration'),
        ('CONTRACTOR', 'Contractor Registration'),
    ]
    
    registration_type = models.CharField(max_length=20, choices=REGISTRATION_TYPE)
    
    # For project registrations
    project_name = models.CharField(max_length=200, blank=True)
    project_location = models.TextField(blank=True)
    project_value = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    
    # For contractor registrations
    contractor_name = models.CharField(max_length=200, blank=True)
    contractor_category = models.CharField(max_length=100, blank=True)
    
    registration_number = models.CharField(max_length=100, unique=True)
    registration_date = models.DateField()
    expiry_date = models.DateField(blank=True, null=True)
    
    registration_certificate = models.FileField(upload_to='compliance/licences/nca/')
    
    is_active = models.BooleanField(default=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'NCA Registration'
        verbose_name_plural = 'NCA Registrations'
        ordering = ['-registration_date']
    
    def __str__(self):
        if self.registration_type == 'PROJECT':
            return f"NCA Project: {self.project_name}"
        return f"NCA Contractor: {self.contractor_name}"


class CountyBusinessPermit(models.Model):
    """
    County-level business permits and approvals
    """
    county_name = models.CharField(max_length=100)
    sub_county = models.CharField(max_length=100, blank=True)
    ward = models.CharField(max_length=100, blank=True)
    
    business_location = models.TextField(help_text='Physical address of business premises')
    business_activity = models.CharField(max_length=200)
    
    permit_number = models.CharField(max_length=100, unique=True)
    permit_type = models.CharField(max_length=100, help_text='e.g., Trade License, SBP, etc.')
    
    issue_date = models.DateField()
    expiry_date = models.DateField()
    annual_fee = models.DecimalField(max_digits=10, decimal_places=2)
    
    permit_document = models.FileField(upload_to='compliance/licences/county/')
    payment_receipt = models.FileField(upload_to='compliance/licences/county/receipts/', blank=True, null=True)
    
    # Renewal tracking
    renewal_due_date = models.DateField()
    renewed = models.BooleanField(default=False)
    
    # County contact reference
    county_contact_person = models.CharField(max_length=200, blank=True)
    county_contact_phone = models.CharField(max_length=50, blank=True)
    county_contact_email = models.EmailField(blank=True)
    
    is_active = models.BooleanField(default=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'County Business Permit'
        verbose_name_plural = 'County Business Permits'
        ordering = ['county_name', '-expiry_date']
    
    def __str__(self):
        return f"{self.county_name} - {self.permit_number} ({self.expiry_date})"


# ============================================================================
# 3. LAND ACQUISITION AND DUE DILIGENCE
# ============================================================================

class LandAcquisitionDueDiligence(models.Model):
    """
    Due diligence checklist and sign-off for land acquisitions
    """
    STATUS_CHOICES = [
        ('INITIATED', 'Initiated'),
        ('IN_PROGRESS', 'In Progress'),
        ('LEGAL_REVIEW', 'Legal Review'),
        ('FINANCE_REVIEW', 'Finance Review'),
        ('OPS_REVIEW', 'Operations Review'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('ON_HOLD', 'On Hold'),
    ]
    
    property_reference = models.CharField(max_length=100, unique=True)
    property_description = models.TextField()
    property_location = models.TextField()
    
    proposed_purchase_price = models.DecimalField(max_digits=15, decimal_places=2)
    deposit_amount = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    deposit_paid = models.BooleanField(default=False)
    deposit_paid_date = models.DateField(blank=True, null=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='INITIATED')
    
    # Land search and verification
    land_search_completed = models.BooleanField(default=False)
    land_search_date = models.DateField(blank=True, null=True)
    land_search_document = models.FileField(upload_to='compliance/land_dd/searches/', blank=True, null=True)
    
    registered_owner_verified = models.BooleanField(default=False)
    registered_owner_name = models.CharField(max_length=200, blank=True)
    
    encumbrances_found = models.BooleanField(default=False)
    encumbrances_details = models.TextField(blank=True, help_text='Details of charges, caveats, etc.')
    
    tenure_type = models.CharField(max_length=100, blank=True, help_text='Freehold, Leasehold, etc.')
    user_restrictions = models.TextField(blank=True)
    
    # Boundary and survey verification
    survey_verification_done = models.BooleanField(default=False)
    survey_report = models.FileField(upload_to='compliance/land_dd/surveys/', blank=True, null=True)
    boundaries_confirmed = models.BooleanField(default=False)
    access_confirmed = models.BooleanField(default=False)
    
    # Site visit
    site_visit_completed = models.BooleanField(default=False)
    site_visit_date = models.DateField(blank=True, null=True)
    site_visit_report = models.FileField(upload_to='compliance/land_dd/site_visits/', blank=True, null=True)
    
    # Consents and clearances
    land_rates_cleared = models.BooleanField(default=False)
    land_rates_clearance_document = models.FileField(upload_to='compliance/land_dd/clearances/', blank=True, null=True)
    
    land_rent_cleared = models.BooleanField(default=False)
    land_rent_clearance_document = models.FileField(upload_to='compliance/land_dd/clearances/', blank=True, null=True)
    
    spousal_consent_required = models.BooleanField(default=False)
    spousal_consent_obtained = models.BooleanField(default=False)
    spousal_consent_document = models.FileField(upload_to='compliance/land_dd/consents/', blank=True, null=True)
    
    lender_consent_required = models.BooleanField(default=False)
    lender_consent_obtained = models.BooleanField(default=False)
    lender_consent_document = models.FileField(upload_to='compliance/land_dd/consents/', blank=True, null=True)
    
    # Land Control Board consent
    lcb_consent_required = models.BooleanField(default=False, verbose_name='Land Control Board Consent Required')
    lcb_consent_obtained = models.BooleanField(default=False)
    lcb_consent_document = models.FileField(upload_to='compliance/land_dd/lcb/', blank=True, null=True, verbose_name='LCB Consent Document')
    lcb_application_date = models.DateField(blank=True, null=True)
    
    # Sign-off tracking
    legal_sign_off = models.BooleanField(default=False)
    legal_sign_off_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='legal_signoffs')
    legal_sign_off_date = models.DateField(blank=True, null=True)
    legal_comments = models.TextField(blank=True)
    
    finance_sign_off = models.BooleanField(default=False)
    finance_sign_off_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='finance_signoffs')
    finance_sign_off_date = models.DateField(blank=True, null=True)
    finance_comments = models.TextField(blank=True)
    
    operations_sign_off = models.BooleanField(default=False)
    operations_sign_off_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='ops_signoffs')
    operations_sign_off_date = models.DateField(blank=True, null=True)
    operations_comments = models.TextField(blank=True)
    
    # Final approval
    final_approval = models.BooleanField(default=False)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='land_acquisition_approvals')
    approval_date = models.DateField(blank=True, null=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='land_dd_created')
    
    class Meta:
        verbose_name = 'Land Acquisition Due Diligence'
        verbose_name_plural = 'Land Acquisition Due Diligence'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.property_reference} - {self.get_status_display()}"
    
    def all_clearances_obtained(self):
        """Check if all required clearances are obtained"""
        checks = [
            self.land_rates_cleared,
            self.land_rent_cleared,
        ]
        
        if self.spousal_consent_required:
            checks.append(self.spousal_consent_obtained)
        
        if self.lender_consent_required:
            checks.append(self.lender_consent_obtained)
        
        if self.lcb_consent_required:
            checks.append(self.lcb_consent_obtained)
        
        return all(checks)
    
    def all_sign_offs_complete(self):
        """Check if all departmental sign-offs are complete"""
        return all([
            self.legal_sign_off,
            self.finance_sign_off,
            self.operations_sign_off
        ])


# ============================================================================
# 4. PLANNING AND SUBDIVISION APPROVALS
# ============================================================================

class SubdivisionProject(models.Model):
    """
    Subdivision workflow with approvals and environmental compliance
    """
    STATUS_CHOICES = [
        ('FEASIBILITY', 'Planning Feasibility'),
        ('COUNTY_APPLICATION', 'County Planning Application'),
        ('PUBLIC_PARTICIPATION', 'Public Participation'),
        ('ENVIRONMENTAL_SCREENING', 'Environmental Screening'),
        ('NEMA_APPROVAL', 'NEMA Approval Process'),
        ('SURVEY_INSTRUCTIONS', 'Survey Instructions Issued'),
        ('SURVEY_COMPLETION', 'Survey Completion'),
        ('FINAL_APPROVAL', 'Final Approval Obtained'),
        ('COMPLETED', 'Completed'),
        ('ON_HOLD', 'On Hold'),
    ]
    
    project_name = models.CharField(max_length=200)
    project_reference = models.CharField(max_length=100, unique=True)
    project_location = models.TextField()
    county = models.CharField(max_length=100)
    
    parent_parcel_number = models.CharField(max_length=100)
    parent_parcel_size = models.DecimalField(max_digits=12, decimal_places=4, help_text='Size in acres/hectares')
    
    proposed_number_of_plots = models.IntegerField()
    subdivision_type = models.CharField(max_length=100, help_text='e.g., Residential, Commercial, Mixed')
    
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='FEASIBILITY')
    
    # Planning feasibility
    feasibility_study_completed = models.BooleanField(default=False)
    feasibility_report = models.FileField(upload_to='compliance/subdivision/feasibility/', blank=True, null=True)
    
    # County planning approval
    county_application_submitted = models.BooleanField(default=False)
    county_application_date = models.DateField(blank=True, null=True)
    county_application_reference = models.CharField(max_length=100, blank=True)
    
    county_approval_obtained = models.BooleanField(default=False)
    county_approval_date = models.DateField(blank=True, null=True)
    county_approval_document = models.FileField(upload_to='compliance/subdivision/county_approvals/', blank=True, null=True)
    county_approval_conditions = models.TextField(blank=True)
    
    # Public participation
    public_participation_required = models.BooleanField(default=False)
    public_participation_completed = models.BooleanField(default=False)
    public_participation_date = models.DateField(blank=True, null=True)
    public_participation_report = models.FileField(upload_to='compliance/subdivision/public_participation/', blank=True, null=True)
    
    # Environmental screening and NEMA
    environmental_assessment_required = models.BooleanField(default=False)
    environmental_assessment_type = models.CharField(max_length=100, blank=True, help_text='EIA, EMCA, etc.')
    
    environmental_expert_registered = models.BooleanField(default=False)
    environmental_expert_name = models.CharField(max_length=200, blank=True)
    environmental_expert_registration = models.CharField(max_length=100, blank=True)
    
    nema_approval_obtained = models.BooleanField(default=False)
    nema_approval_date = models.DateField(blank=True, null=True)
    nema_licence_number = models.CharField(max_length=100, blank=True)
    nema_approval_document = models.FileField(upload_to='compliance/subdivision/nema/', blank=True, null=True)
    
    # Survey instructions and completion
    survey_instructions_issued = models.BooleanField(default=False)
    survey_instructions_date = models.DateField(blank=True, null=True)
    surveyor_name = models.CharField(max_length=200, blank=True)
    surveyor_registration = models.CharField(max_length=100, blank=True)
    
    survey_completed = models.BooleanField(default=False)
    survey_completion_date = models.DateField(blank=True, null=True)
    survey_plan = models.FileField(upload_to='compliance/subdivision/survey_plans/', blank=True, null=True)
    
    # Final stamped approvals
    final_approval_obtained = models.BooleanField(default=False)
    final_approval_date = models.DateField(blank=True, null=True)
    stamped_approval_document = models.FileField(upload_to='compliance/subdivision/final_approvals/', blank=True, null=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    project_manager = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='managed_subdivisions')
    
    class Meta:
        verbose_name = 'Subdivision Project'
        verbose_name_plural = 'Subdivision Projects'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.project_name} - {self.get_status_display()}"


# ============================================================================
# 5. SURVEYING AND TITLING PROCESSES
# ============================================================================

class SurveyorRegistration(models.Model):
    """
    Qualified and licensed surveyor registry
    """
    surveyor_name = models.CharField(max_length=200)
    surveyor_firm = models.CharField(max_length=200, blank=True)
    
    registration_number = models.CharField(max_length=100, unique=True)
    registration_body = models.CharField(max_length=200, default='Institution of Surveyors of Kenya')
    
    licence_number = models.CharField(max_length=100)
    licence_expiry_date = models.DateField()
    
    licence_document = models.FileField(upload_to='compliance/surveying/licences/')
    
    is_active = models.BooleanField(default=True)
    
    contact_phone = models.CharField(max_length=50, blank=True)
    contact_email = models.EmailField(blank=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Surveyor Registration'
        verbose_name_plural = 'Surveyor Registrations'
        ordering = ['surveyor_name']
    
    def __str__(self):
        return f"{self.surveyor_name} - {self.registration_number}"


class TitleRegistrationPack(models.Model):
    """
    Registration quality control and title pack assembly
    """
    STATUS_CHOICES = [
        ('SURVEY_PENDING', 'Survey Pending'),
        ('SURVEY_COMPLETED', 'Survey Completed'),
        ('RECONCILIATION', 'Reconciliation in Progress'),
        ('REGISTRY_SUBMISSION', 'Submitted to Registry'),
        ('REGISTERED', 'Registered'),
        ('QUALITY_ISSUES', 'Quality Issues'),
    ]
    
    parcel_number = models.CharField(max_length=100, unique=True)
    parcel_description = models.TextField()
    parcel_size = models.DecimalField(max_digits=12, decimal_places=4, help_text='Size in acres/hectares')
    
    subdivision_project = models.ForeignKey(SubdivisionProject, on_delete=models.SET_NULL, null=True, blank=True, related_name='title_packs')
    
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='SURVEY_PENDING')
    
    # Survey deliverables
    mutation_form = models.FileField(upload_to='compliance/titling/mutations/', blank=True, null=True)
    deed_plan = models.FileField(upload_to='compliance/titling/deed_plans/', blank=True, null=True)
    survey_plan = models.FileField(upload_to='compliance/titling/survey_plans/', blank=True, null=True)
    beacon_certificate = models.FileField(upload_to='compliance/titling/beacons/', blank=True, null=True)
    registry_index_map = models.FileField(upload_to='compliance/titling/index_maps/', blank=True, null=True)
    
    # Surveyor details
    surveyor = models.ForeignKey(SurveyorRegistration, on_delete=models.SET_NULL, null=True)
    survey_completion_date = models.DateField(blank=True, null=True)
    
    # Reconciliation checks
    survey_matches_subdivision = models.BooleanField(default=False)
    registry_records_updated = models.BooleanField(default=False)
    reconciliation_notes = models.TextField(blank=True)
    
    # Registration tracking
    registry_application_date = models.DateField(blank=True, null=True)
    registry_application_reference = models.CharField(max_length=100, blank=True)
    
    registration_completed = models.BooleanField(default=False)
    registration_date = models.DateField(blank=True, null=True)
    title_number = models.CharField(max_length=100, blank=True)
    title_document = models.FileField(upload_to='compliance/titling/titles/', blank=True, null=True)
    
    # Quality assurance
    qa_passed = models.BooleanField(default=False)
    qa_checked_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='qa_checks')
    qa_check_date = models.DateField(blank=True, null=True)
    qa_notes = models.TextField(blank=True)
    
    audit_ready = models.BooleanField(default=False)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Title Registration Pack'
        verbose_name_plural = 'Title Registration Packs'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.parcel_number} - {self.get_status_display()}"


# ============================================================================
# 6. SALE AGREEMENTS, MARKETING CONDUCT, AND CONSUMER PROTECTION
# ============================================================================

class SaleAgreementTemplate(models.Model):
    """
    Standard templates for sale documents with consistent clauses
    """
    TEMPLATE_TYPE = [
        ('OFFER', 'Offer Letter'),
        ('RESERVATION', 'Reservation Agreement'),
        ('SALE_AGREEMENT', 'Sale Agreement'),
        ('COMPLETION', 'Completion Document'),
    ]
    
    template_name = models.CharField(max_length=200)
    template_type = models.CharField(max_length=20, choices=TEMPLATE_TYPE)
    template_version = models.CharField(max_length=20)
    
    template_document = models.FileField(upload_to='compliance/sale_templates/')
    effective_date = models.DateField()
    
    # Key clauses checklist
    deposit_handling_clause = models.BooleanField(default=False)
    conditions_precedent_clause = models.BooleanField(default=False)
    completion_timeline_clause = models.BooleanField(default=False)
    default_remedies_clause = models.BooleanField(default=False)
    dispute_resolution_clause = models.BooleanField(default=False)
    refund_policy_clause = models.BooleanField(default=False)
    
    is_active = models.BooleanField(default=True)
    approved_by_legal = models.BooleanField(default=False)
    legal_approval_date = models.DateField(blank=True, null=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Sale Agreement Template'
        verbose_name_plural = 'Sale Agreement Templates'
        ordering = ['-effective_date']
    
    def __str__(self):
        return f"{self.template_name} v{self.template_version}"


class PropertyListing(models.Model):
    """
    Marketing listings with consumer protection compliance
    """
    LISTING_STATUS = [
        ('DRAFT', 'Draft'),
        ('COMPLIANCE_REVIEW', 'Compliance Review'),
        ('APPROVED', 'Approved'),
        ('ACTIVE', 'Active'),
        ('SOLD', 'Sold'),
        ('WITHDRAWN', 'Withdrawn'),
    ]
    
    listing_reference = models.CharField(max_length=100, unique=True)
    property_name = models.CharField(max_length=200)
    property_location = models.TextField()
    
    # Accuracy requirements (consumer protection)
    advertised_acreage = models.DecimalField(max_digits=12, decimal_places=4)
    acreage_verified = models.BooleanField(default=False)
    acreage_verification_document = models.FileField(upload_to='compliance/listings/verifications/', blank=True, null=True)
    
    tenure_type = models.CharField(max_length=100, help_text='Freehold, Leasehold, etc.')
    tenure_verified = models.BooleanField(default=False)
    
    approvals_status = models.TextField(help_text='Status of planning, subdivision, environmental approvals')
    approvals_verified = models.BooleanField(default=False)
    
    utilities_description = models.TextField(help_text='Water, electricity, road access')
    utilities_verified = models.BooleanField(default=False)
    
    access_description = models.TextField()
    access_verified = models.BooleanField(default=False)
    
    advertised_price = models.DecimalField(max_digits=15, decimal_places=2)
    price_breakdown_clear = models.BooleanField(default=False, help_text='Price breakdown transparent')
    
    # Marketing materials compliance
    marketing_script = models.TextField(help_text='Approved marketing script')
    marketing_materials = models.FileField(upload_to='compliance/listings/marketing/', blank=True, null=True)
    
    false_representations_check = models.BooleanField(default=False)
    unfair_practices_check = models.BooleanField(default=False)
    
    # Contract terms clarity
    refund_policy_clear = models.BooleanField(default=False)
    penalty_terms_clear = models.BooleanField(default=False)
    approvals_failure_terms_clear = models.BooleanField(default=False)
    
    # Compliance approval
    status = models.CharField(max_length=20, choices=LISTING_STATUS, default='DRAFT')
    compliance_approved = models.BooleanField(default=False)
    compliance_approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='listing_approvals')
    compliance_approval_date = models.DateField(blank=True, null=True)
    
    go_live_date = models.DateField(blank=True, null=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='listings_created')
    
    class Meta:
        verbose_name = 'Property Listing'
        verbose_name_plural = 'Property Listings'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.listing_reference} - {self.property_name}"


# ============================================================================
# 7. CONVEYANCING AND TRANSFER OF OWNERSHIP
# ============================================================================

class ConveyancingTransaction(models.Model):
    """
    End-to-end transfer process with closing checklist
    """
    STATUS_CHOICES = [
        ('INITIATED', 'Initiated'),
        ('IDENTITY_VERIFICATION', 'Identity Verification'),
        ('INSTRUMENTS_EXECUTION', 'Instruments Execution'),
        ('VALUATION', 'Valuation for Stamp Duty'),
        ('STAMP_DUTY_ASSESSMENT', 'Stamp Duty Assessment'),
        ('STAMP_DUTY_PAYMENT', 'Stamp Duty Payment'),
        ('REGISTRY_SUBMISSION', 'Registry Submission'),
        ('REGISTRATION_REVIEW', 'Registration Review'),
        ('COMPLETED', 'Transfer Completed'),
        ('ON_HOLD', 'On Hold'),
    ]
    
    transaction_reference = models.CharField(max_length=100, unique=True)
    property_parcel_number = models.CharField(max_length=100)
    property_description = models.TextField()
    
    seller_name = models.CharField(max_length=200)
    buyer_name = models.CharField(max_length=200)
    
    sale_price = models.DecimalField(max_digits=15, decimal_places=2)
    
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='INITIATED')
    
    # Advocate details
    advocate_name = models.CharField(max_length=200)
    advocate_firm = models.CharField(max_length=200)
    advocate_registration = models.CharField(max_length=100)
    
    # Identity verification
    seller_id_verified = models.BooleanField(default=False)
    seller_id_document = models.FileField(upload_to='compliance/conveyancing/id_verification/', blank=True, null=True)
    
    buyer_id_verified = models.BooleanField(default=False)
    buyer_id_document = models.FileField(upload_to='compliance/conveyancing/id_verification/', blank=True, null=True)
    
    # Execution of transfer instruments
    transfer_instrument_executed = models.BooleanField(default=False)
    transfer_instrument_date = models.DateField(blank=True, null=True)
    transfer_instrument_document = models.FileField(upload_to='compliance/conveyancing/instruments/', blank=True, null=True)
    
    # Valuation for stamp duty
    valuation_completed = models.BooleanField(default=False)
    valuation_date = models.DateField(blank=True, null=True)
    valuation_amount = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    valuation_report = models.FileField(upload_to='compliance/conveyancing/valuations/', blank=True, null=True)
    
    # Stamp duty
    stamp_duty_assessed = models.BooleanField(default=False)
    stamp_duty_amount = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    stamp_duty_rate = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, help_text='Percentage')
    
    stamp_duty_paid = models.BooleanField(default=False)
    stamp_duty_payment_date = models.DateField(blank=True, null=True)
    stamp_duty_receipt = models.FileField(upload_to='compliance/conveyancing/stamp_duty/', blank=True, null=True)
    stamp_duty_receipt_number = models.CharField(max_length=100, blank=True)
    
    # Registry submission (ArdhiSasa workflow)
    registry_application_submitted = models.BooleanField(default=False)
    registry_submission_date = models.DateField(blank=True, null=True)
    registry_application_reference = models.CharField(max_length=100, blank=True)
    
    registry_review_completed = models.BooleanField(default=False)
    registry_review_date = models.DateField(blank=True, null=True)
    
    # Registration completion
    registration_completed = models.BooleanField(default=False)
    registration_date = models.DateField(blank=True, null=True)
    new_title_number = models.CharField(max_length=100, blank=True)
    registered_title_document = models.FileField(upload_to='compliance/conveyancing/titles/', blank=True, null=True)
    
    # Closing checklist sign-off
    closing_checklist_complete = models.BooleanField(default=False)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='conveyancing_approvals')
    approval_date = models.DateField(blank=True, null=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='conveyancing_created')
    
    class Meta:
        verbose_name = 'Conveyancing Transaction'
        verbose_name_plural = 'Conveyancing Transactions'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.transaction_reference} - {self.get_status_display()}"


# ============================================================================
# 8. TAX COMPLIANCE
# ============================================================================

class TaxComplianceRegister(models.Model):
    """
    Master tax compliance register
    """
    TAX_TYPE = [
        ('CIT', 'Corporate Income Tax'),
        ('VAT', 'Value Added Tax'),
        ('CGT', 'Capital Gains Tax'),
        ('STAMP_DUTY', 'Stamp Duty'),
        ('WITHHOLDING', 'Withholding Tax'),
        ('OTHER', 'Other'),
    ]
    
    tax_type = models.CharField(max_length=20, choices=TAX_TYPE)
    tax_period = models.DateField(help_text='Period end date')
    financial_year = models.IntegerField()
    
    # Tax determination
    taxable_amount = models.DecimalField(max_digits=15, decimal_places=2)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, help_text='Percentage or actual rate')
    tax_computed = models.DecimalField(max_digits=15, decimal_places=2)
    
    # Reconciliation to accounting
    accounting_reconciliation_done = models.BooleanField(default=False)
    reconciliation_document = models.FileField(upload_to='compliance/tax/reconciliations/', blank=True, null=True)
    
    # Filing and payment
    filing_due_date = models.DateField()
    filed = models.BooleanField(default=False)
    filing_date = models.DateField(blank=True, null=True)
    filing_reference = models.CharField(max_length=100, blank=True)
    
    payment_due_date = models.DateField()
    paid = models.BooleanField(default=False)
    payment_date = models.DateField(blank=True, null=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    payment_receipt = models.FileField(upload_to='compliance/tax/receipts/', blank=True, null=True)
    
    # Professional advice tracking
    professional_advice_obtained = models.BooleanField(default=False)
    advisor_name = models.CharField(max_length=200, blank=True)
    advice_document = models.FileField(upload_to='compliance/tax/advice/', blank=True, null=True)
    
    # Board approval for incentives
    incentive_applied = models.BooleanField(default=False)
    board_approved = models.BooleanField(default=False)
    board_approval_date = models.DateField(blank=True, null=True)
    board_resolution_reference = models.CharField(max_length=100, blank=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Tax Compliance Entry'
        verbose_name_plural = 'Tax Compliance Register'
        ordering = ['-tax_period']
    
    def __str__(self):
        return f"{self.get_tax_type_display()} - {self.tax_period}"


class VATRegistration(models.Model):
    """
    VAT registration and compliance tracking
    """
    registration_date = models.DateField()
    vat_pin = models.CharField(max_length=50, unique=True)
    registration_certificate = models.FileField(upload_to='compliance/tax/vat_registration/')
    
    annual_turnover_threshold = models.DecimalField(max_digits=15, decimal_places=2, default=5000000, help_text='KES')
    current_annual_turnover = models.DecimalField(max_digits=15, decimal_places=2)
    
    standard_rate = models.DecimalField(max_digits=5, decimal_places=2, default=16.00, help_text='Current standard VAT rate %')
    
    is_active = models.BooleanField(default=True)
    
    # Filing history
    last_filing_date = models.DateField(blank=True, null=True)
    last_filing_period = models.DateField(blank=True, null=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'VAT Registration'
        verbose_name_plural = 'VAT Registrations'
    
    def __str__(self):
        return f"VAT Registration - {self.vat_pin}"


class CapitalGainsTaxTransaction(models.Model):
    """
    Capital gains tax on property disposals
    """
    transaction_date = models.DateField()
    property_description = models.TextField()
    property_parcel_number = models.CharField(max_length=100)
    
    # Purchase/acquisition cost
    acquisition_date = models.DateField()
    acquisition_cost = models.DecimalField(max_digits=15, decimal_places=2)
    improvement_costs = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Disposal
    disposal_price = models.DecimalField(max_digits=15, decimal_places=2)
    disposal_costs = models.DecimalField(max_digits=15, decimal_places=2, default=0, help_text='Legal fees, agent commissions, etc.')
    
    # CGT computation
    net_gain = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    cgt_rate = models.DecimalField(max_digits=5, decimal_places=2, help_text='Prevailing CGT rate %')
    cgt_amount = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    
    # Payment tracking
    payment_due_date = models.DateField()
    paid = models.BooleanField(default=False)
    payment_date = models.DateField(blank=True, null=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    payment_receipt = models.FileField(upload_to='compliance/tax/cgt/', blank=True, null=True)
    
    # Transfer alignment
    transfer_transaction = models.OneToOneField(ConveyancingTransaction, on_delete=models.SET_NULL, null=True, blank=True, related_name='cgt_transaction')
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Capital Gains Tax Transaction'
        verbose_name_plural = 'Capital Gains Tax Transactions'
        ordering = ['-transaction_date']
    
    def __str__(self):
        return f"CGT - {self.property_parcel_number} ({self.transaction_date})"
    
    def save(self, *args, **kwargs):
        # Auto-compute net gain and CGT
        if self.disposal_price and self.acquisition_cost:
            self.net_gain = self.disposal_price - self.acquisition_cost - self.improvement_costs - self.disposal_costs
            if self.net_gain > 0 and self.cgt_rate:
                self.cgt_amount = (self.net_gain * self.cgt_rate) / 100
        super().save(*args, **kwargs)


# ============================================================================
# 9. ANTI-MONEY LAUNDERING (AML) AND COUNTER-TERRORISM FINANCING (CTF)
# ============================================================================

class AMLProgram(models.Model):
    """
    AML/CFT program documentation and risk assessment
    """
    program_version = models.CharField(max_length=20)
    effective_date = models.DateField()
    
    risk_assessment_document = models.FileField(upload_to='compliance/aml/risk_assessments/')
    risk_assessment_date = models.DateField()
    next_review_date = models.DateField()
    
    cdd_policy_document = models.FileField(upload_to='compliance/aml/policies/', verbose_name='Customer Due Diligence Policy')
    beneficial_ownership_policy = models.FileField(upload_to='compliance/aml/policies/')
    sof_sow_policy = models.FileField(upload_to='compliance/aml/policies/', verbose_name='Source of Funds/Wealth Policy')
    sanctions_screening_policy = models.FileField(upload_to='compliance/aml/policies/')
    
    training_program_document = models.FileField(upload_to='compliance/aml/training/')
    last_training_date = models.DateField(blank=True, null=True)
    next_training_date = models.DateField(blank=True, null=True)
    
    is_current = models.BooleanField(default=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'AML/CFT Program'
        verbose_name_plural = 'AML/CFT Programs'
        ordering = ['-effective_date']
    
    def __str__(self):
        return f"AML Program v{self.program_version} - {self.effective_date}"


class CustomerDueDiligence(models.Model):
    """
    Customer due diligence records for transactions
    """
    CUSTOMER_TYPE = [
        ('INDIVIDUAL', 'Individual'),
        ('CORPORATE', 'Corporate Entity'),
        ('TRUST', 'Trust'),
        ('PARTNERSHIP', 'Partnership'),
    ]
    
    RISK_LEVEL = [
        ('LOW', 'Low Risk'),
        ('MEDIUM', 'Medium Risk'),
        ('HIGH', 'High Risk'),
    ]
    
    customer_name = models.CharField(max_length=200)
    customer_type = models.CharField(max_length=20, choices=CUSTOMER_TYPE)
    
    # Identity verification
    id_document_type = models.CharField(max_length=100, help_text='ID, Passport, Certificate of Incorporation, etc.')
    id_document_number = models.CharField(max_length=100)
    id_document_copy = models.FileField(upload_to='compliance/aml/cdd/identity/')
    id_verified = models.BooleanField(default=False)
    id_verification_date = models.DateField(blank=True, null=True)
    
    # Address verification
    residential_address = models.TextField()
    address_verification_document = models.FileField(upload_to='compliance/aml/cdd/address/', blank=True, null=True)
    address_verified = models.BooleanField(default=False)
    
    # For corporate entities
    incorporation_documents = models.FileField(upload_to='compliance/aml/cdd/incorporation/', blank=True, null=True)
    directors_register_copy = models.FileField(upload_to='compliance/aml/cdd/directors/', blank=True, null=True)
    
    # Beneficial ownership
    beneficial_ownership_completed = models.BooleanField(default=False)
    beneficial_ownership_document = models.FileField(upload_to='compliance/aml/cdd/beneficial_ownership/', blank=True, null=True)
    
    # Source of funds/wealth
    source_of_funds = models.TextField(help_text='Description of source of funds')
    source_of_wealth = models.TextField(help_text='Description of source of wealth')
    sof_sow_verified = models.BooleanField(default=False)
    sof_sow_verification_document = models.FileField(upload_to='compliance/aml/cdd/sof_sow/', blank=True, null=True)
    
    # Risk assessment
    risk_level = models.CharField(max_length=10, choices=RISK_LEVEL, default='LOW')
    risk_assessment_notes = models.TextField()
    
    # Enhanced due diligence (for high risk)
    edd_required = models.BooleanField(default=False, verbose_name='Enhanced Due Diligence Required')
    edd_completed = models.BooleanField(default=False)
    edd_document = models.FileField(upload_to='compliance/aml/cdd/edd/', blank=True, null=True)
    
    # Sanctions screening
    sanctions_screening_completed = models.BooleanField(default=False)
    sanctions_screening_date = models.DateField(blank=True, null=True)
    sanctions_screening_result = models.TextField(blank=True)
    sanctions_hit = models.BooleanField(default=False)
    
    # Approval
    cdd_approved = models.BooleanField(default=False)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='cdd_approvals')
    approval_date = models.DateField(blank=True, null=True)
    
    # Transaction link
    transaction_value = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    transaction_date = models.DateField(blank=True, null=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='cdd_created')
    
    class Meta:
        verbose_name = 'Customer Due Diligence Record'
        verbose_name_plural = 'Customer Due Diligence Records'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.customer_name} - {self.get_risk_level_display()}"


class SuspiciousActivityReport(models.Model):
    """
    Suspicious activity reporting to FRC
    """
    STATUS_CHOICES = [
        ('IDENTIFIED', 'Suspicious Activity Identified'),
        ('UNDER_REVIEW', 'Under Internal Review'),
        ('ESCALATED', 'Escalated to MLRO'),
        ('REPORTED', 'Reported to FRC'),
        ('CLOSED', 'Closed - No Action'),
    ]
    
    report_date = models.DateField()
    report_reference = models.CharField(max_length=100, unique=True)
    
    customer_name = models.CharField(max_length=200)
    cdd_record = models.ForeignKey(CustomerDueDiligence, on_delete=models.SET_NULL, null=True, blank=True)
    
    transaction_description = models.TextField()
    transaction_value = models.DecimalField(max_digits=15, decimal_places=2)
    transaction_date = models.DateField()
    
    suspicion_description = models.TextField(help_text='Describe the suspicious indicators')
    red_flags_identified = models.TextField()
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='IDENTIFIED')
    
    # Internal review
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='sar_reviews')
    review_date = models.DateField(blank=True, null=True)
    review_notes = models.TextField(blank=True)
    
    # MLRO escalation
    escalated_to_mlro = models.BooleanField(default=False, verbose_name='Escalated to Money Laundering Reporting Officer')
    mlro_name = models.CharField(max_length=200, blank=True)
    escalation_date = models.DateField(blank=True, null=True)
    
    # FRC reporting
    reported_to_frc = models.BooleanField(default=False)
    frc_report_date = models.DateField(blank=True, null=True)
    frc_report_reference = models.CharField(max_length=100, blank=True)
    frc_acknowledgement = models.FileField(upload_to='compliance/aml/sar/frc/', blank=True, null=True)
    
    # Tipping off prevention
    customer_notified = models.BooleanField(default=False, help_text='Should always be FALSE')
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Suspicious Activity Report (SAR)'
        verbose_name_plural = 'Suspicious Activity Reports'
        ordering = ['-report_date']
    
    def __str__(self):
        return f"SAR {self.report_reference} - {self.customer_name}"


# ============================================================================
# 10. DATA PROTECTION COMPLIANCE
# ============================================================================

class DataProtectionProgram(models.Model):
    """
    Data protection program and ODPC registration
    """
    program_version = models.CharField(max_length=20)
    effective_date = models.DateField()
    
    # ODPC registration
    odpc_registered = models.BooleanField(default=False, verbose_name='Registered with ODPC')
    odpc_registration_number = models.CharField(max_length=100, blank=True)
    odpc_registration_date = models.DateField(blank=True, null=True)
    odpc_certificate = models.FileField(upload_to='compliance/data_protection/odpc/', blank=True, null=True)
    
    # Policy documents
    data_protection_policy = models.FileField(upload_to='compliance/data_protection/policies/')
    privacy_notice_template = models.FileField(upload_to='compliance/data_protection/notices/')
    breach_response_plan = models.FileField(upload_to='compliance/data_protection/plans/')
    retention_schedule = models.FileField(upload_to='compliance/data_protection/schedules/')
    
    # Technical measures
    encryption_implemented = models.BooleanField(default=False)
    secure_backups_implemented = models.BooleanField(default=False)
    role_based_access_implemented = models.BooleanField(default=False)
    
    is_current = models.BooleanField(default=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Data Protection Program'
        verbose_name_plural = 'Data Protection Programs'
        ordering = ['-effective_date']
    
    def __str__(self):
        return f"Data Protection Program v{self.program_version}"


class DataProcessingActivity(models.Model):
    """
    Lawful basis mapping for each dataset/processing activity
    """
    LAWFUL_BASIS = [
        ('CONSENT', 'Consent'),
        ('CONTRACT', 'Performance of Contract'),
        ('LEGAL_OBLIGATION', 'Legal Obligation'),
        ('VITAL_INTERESTS', 'Vital Interests'),
        ('PUBLIC_TASK', 'Public Task'),
        ('LEGITIMATE_INTERESTS', 'Legitimate Interests'),
    ]
    
    CONTROLLER_PROCESSOR = [
        ('CONTROLLER', 'Data Controller'),
        ('PROCESSOR', 'Data Processor'),
        ('JOINT', 'Joint Controller'),
    ]
    
    activity_name = models.CharField(max_length=200)
    activity_description = models.TextField()
    
    data_categories = models.TextField(help_text='Types of personal data processed')
    data_subjects = models.TextField(help_text='Categories of data subjects')
    
    lawful_basis = models.CharField(max_length=30, choices=LAWFUL_BASIS)
    lawful_basis_documentation = models.FileField(upload_to='compliance/data_protection/lawful_basis/', blank=True, null=True)
    
    controller_processor_status = models.CharField(max_length=20, choices=CONTROLLER_PROCESSOR)
    
    # Privacy notice
    privacy_notice_provided = models.BooleanField(default=False)
    privacy_notice_document = models.FileField(upload_to='compliance/data_protection/privacy_notices/', blank=True, null=True)
    
    # Data retention
    retention_period = models.CharField(max_length=100, help_text='How long data is retained')
    deletion_procedure = models.TextField(help_text='How data is deleted/anonymized')
    
    # Security measures
    security_measures = models.TextField(help_text='Technical and organizational security measures')
    
    # Third party sharing
    third_party_sharing = models.BooleanField(default=False)
    third_parties_list = models.TextField(blank=True, help_text='List of third parties data is shared with')
    data_transfer_agreements = models.FileField(upload_to='compliance/data_protection/dtas/', blank=True, null=True)
    
    is_active = models.BooleanField(default=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Data Processing Activity'
        verbose_name_plural = 'Data Processing Activities'
        ordering = ['activity_name']
    
    def __str__(self):
        return self.activity_name


class DataBreachIncident(models.Model):
    """
    Data breach incident tracking and ODPC notification
    """
    SEVERITY = [
        ('LOW', 'Low Risk'),
        ('MEDIUM', 'Medium Risk'),
        ('HIGH', 'High Risk'),
        ('CRITICAL', 'Critical'),
    ]
    
    incident_date = models.DateTimeField()
    incident_reference = models.CharField(max_length=100, unique=True)
    
    incident_description = models.TextField()
    data_affected = models.TextField(help_text='Types and volume of data affected')
    individuals_affected_count = models.IntegerField(help_text='Number of data subjects affected')
    
    severity = models.CharField(max_length=10, choices=SEVERITY)
    
    # Containment
    breach_contained = models.BooleanField(default=False)
    containment_date = models.DateTimeField(blank=True, null=True)
    containment_actions = models.TextField(blank=True)
    
    # Investigation
    root_cause = models.TextField(blank=True)
    investigation_report = models.FileField(upload_to='compliance/data_protection/breaches/', blank=True, null=True)
    
    # ODPC notification (72 hours for high risk)
    odpc_notification_required = models.BooleanField(default=False)
    odpc_notified = models.BooleanField(default=False)
    odpc_notification_date = models.DateTimeField(blank=True, null=True)
    odpc_notification_reference = models.CharField(max_length=100, blank=True)
    
    # Data subject notification
    data_subjects_notified = models.BooleanField(default=False)
    notification_date = models.DateField(blank=True, null=True)
    notification_method = models.TextField(blank=True)
    
    # Remediation
    remediation_actions = models.TextField(blank=True)
    remediation_completed = models.BooleanField(default=False)
    remediation_date = models.DateField(blank=True, null=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reported_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Data Breach Incident'
        verbose_name_plural = 'Data Breach Incidents'
        ordering = ['-incident_date']
    
    def __str__(self):
        return f"Breach {self.incident_reference} - {self.get_severity_display()}"


# ============================================================================
# 11. WORKPLACE HEALTH, SAFETY, AND EMPLOYMENT COMPLIANCE
# ============================================================================

class OccupationalSafetyProgram(models.Model):
    """
    OSH program with risk assessments and audit tracking
    """
    program_version = models.CharField(max_length=20)
    effective_date = models.DateField()
    
    osh_policy_document = models.FileField(upload_to='compliance/osh/policies/')
    
    # Risk assessments
    risk_assessment_completed = models.BooleanField(default=False)
    risk_assessment_date = models.DateField(blank=True, null=True)
    risk_assessment_document = models.FileField(upload_to='compliance/osh/risk_assessments/', blank=True, null=True)
    next_assessment_date = models.DateField(blank=True, null=True)
    
    # First aid readiness
    first_aid_kits_available = models.BooleanField(default=False)
    first_aiders_count = models.IntegerField(default=0)
    first_aiders_list = models.TextField(blank=True)
    
    # Incident reporting system
    incident_reporting_system_in_place = models.BooleanField(default=False)
    incident_reporting_procedure = models.FileField(upload_to='compliance/osh/procedures/', blank=True, null=True)
    
    # Contractor safety
    contractor_safety_controls = models.BooleanField(default=False)
    contractor_safety_policy = models.FileField(upload_to='compliance/osh/contractor_safety/', blank=True, null=True)
    
    # Annual audit
    annual_audit_required = models.BooleanField(default=True)
    last_audit_date = models.DateField(blank=True, null=True)
    last_audit_report = models.FileField(upload_to='compliance/osh/audits/', blank=True, null=True)
    next_audit_due_date = models.DateField(blank=True, null=True)
    
    is_current = models.BooleanField(default=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Occupational Safety & Health Program'
        verbose_name_plural = 'OSH Programs'
        ordering = ['-effective_date']
    
    def __str__(self):
        return f"OSH Program v{self.program_version}"


class SafetyIncident(models.Model):
    """
    Workplace safety incident tracking
    """
    INCIDENT_TYPE = [
        ('INJURY', 'Injury'),
        ('NEAR_MISS', 'Near Miss'),
        ('PROPERTY_DAMAGE', 'Property Damage'),
        ('ENVIRONMENTAL', 'Environmental'),
        ('SECURITY', 'Security'),
    ]
    
    SEVERITY = [
        ('MINOR', 'Minor'),
        ('MODERATE', 'Moderate'),
        ('SERIOUS', 'Serious'),
        ('FATAL', 'Fatal'),
    ]
    
    incident_date = models.DateTimeField()
    incident_reference = models.CharField(max_length=100, unique=True)
    
    incident_type = models.CharField(max_length=20, choices=INCIDENT_TYPE)
    severity = models.CharField(max_length=10, choices=SEVERITY)
    
    location = models.TextField()
    incident_description = models.TextField()
    
    # Personnel involved
    person_affected = models.CharField(max_length=200, blank=True)
    witnesses = models.TextField(blank=True)
    
    # Medical response
    first_aid_provided = models.BooleanField(default=False)
    medical_treatment_required = models.BooleanField(default=False)
    medical_facility = models.CharField(max_length=200, blank=True)
    
    # Investigation
    investigation_completed = models.BooleanField(default=False)
    investigation_report = models.FileField(upload_to='compliance/osh/incidents/', blank=True, null=True)
    root_cause = models.TextField(blank=True)
    
    # Corrective actions
    corrective_actions = models.TextField(blank=True)
    actions_completed = models.BooleanField(default=False)
    
    # Regulatory reporting
    ministry_notification_required = models.BooleanField(default=False)
    ministry_notified = models.BooleanField(default=False)
    notification_date = models.DateField(blank=True, null=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reported_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Safety Incident'
        verbose_name_plural = 'Safety Incidents'
        ordering = ['-incident_date']
    
    def __str__(self):
        return f"Incident {self.incident_reference} - {self.get_severity_display()}"


class EmploymentContract(models.Model):
    """
    Employment contracts with fair procedure compliance
    """
    CONTRACT_TYPE = [
        ('PERMANENT', 'Permanent Employment'),
        ('FIXED_TERM', 'Fixed Term Contract'),
        ('CASUAL', 'Casual Employment'),
        ('PROBATION', 'Probation Period'),
    ]
    
    STATUS = [
        ('ACTIVE', 'Active'),
        ('PROBATION', 'On Probation'),
        ('SUSPENDED', 'Suspended'),
        ('TERMINATED', 'Terminated'),
        ('RESIGNED', 'Resigned'),
    ]
    
    employee_name = models.CharField(max_length=200)
    employee_id_number = models.CharField(max_length=50)
    employee_kra_pin = models.CharField(max_length=20)
    
    job_title = models.CharField(max_length=200)
    department = models.CharField(max_length=100)
    
    contract_type = models.CharField(max_length=20, choices=CONTRACT_TYPE)
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True, help_text='For fixed term contracts')
    
    contract_document = models.FileField(upload_to='compliance/employment/contracts/')
    contract_signed = models.BooleanField(default=False)
    contract_signing_date = models.DateField(blank=True, null=True)
    
    status = models.CharField(max_length=20, choices=STATUS, default='ACTIVE')
    
    # Compensation
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2)
    allowances = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Termination tracking
    termination_date = models.DateField(blank=True, null=True)
    termination_reason = models.TextField(blank=True)
    termination_type = models.CharField(max_length=100, blank=True, help_text='Misconduct, Performance, Redundancy, etc.')
    
    # Fair procedure compliance
    fair_procedure_followed = models.BooleanField(default=False)
    right_to_be_heard_given = models.BooleanField(default=False)
    disciplinary_hearing_held = models.BooleanField(default=False)
    hearing_minutes = models.FileField(upload_to='compliance/employment/hearings/', blank=True, null=True)
    
    termination_letter = models.FileField(upload_to='compliance/employment/terminations/', blank=True, null=True)
    
    # Final settlement
    final_settlement_paid = models.BooleanField(default=False)
    final_settlement_date = models.DateField(blank=True, null=True)
    final_settlement_amount = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Employment Contract'
        verbose_name_plural = 'Employment Contracts'
        ordering = ['employee_name']
    
    def __str__(self):
        return f"{self.employee_name} - {self.job_title}"


# ============================================================================
# 12. STATUTORY PAYROLL DEDUCTIONS AND MANDATORY REMITTANCES
# ============================================================================

class PayrollPeriod(models.Model):
    """
    Monthly payroll compliance with statutory deductions tracking
    """
    STATUS_CHOICES = [
        ('DRAFT', 'Draft'),
        ('APPROVED', 'Approved'),
        ('PROCESSED', 'Processed'),
        ('REMITTED', 'All Remittances Complete'),
    ]
    
    payroll_month = models.DateField(help_text='First day of payroll month')
    payroll_reference = models.CharField(max_length=100, unique=True)
    
    # Payroll totals
    gross_pay_total = models.DecimalField(max_digits=15, decimal_places=2)
    taxable_benefits_total = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    statutory_deductions_total = models.DecimalField(max_digits=15, decimal_places=2)
    net_pay_total = models.DecimalField(max_digits=15, decimal_places=2)
    
    # Payroll register
    payroll_register_document = models.FileField(upload_to='compliance/payroll/registers/')
    payroll_locked = models.BooleanField(default=False)
    
    # Approval
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='payroll_approvals')
    approval_date = models.DateField(blank=True, null=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT')
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='payroll_created')
    
    class Meta:
        verbose_name = 'Payroll Period'
        verbose_name_plural = 'Payroll Periods'
        ordering = ['-payroll_month']
    
    def __str__(self):
        return f"Payroll {self.payroll_month.strftime('%B %Y')} - {self.payroll_reference}"


class PAYERemittance(models.Model):
    """
    PAYE (Pay As You Earn) tax remittance tracking
    """
    payroll_period = models.OneToOneField(PayrollPeriod, on_delete=models.CASCADE, related_name='paye_remittance')
    
    paye_amount = models.DecimalField(max_digits=15, decimal_places=2)
    
    # Due date is 9th day of following month
    due_date = models.DateField()
    
    # iTax filing
    filed_on_itax = models.BooleanField(default=False)
    filing_date = models.DateField(blank=True, null=True)
    filing_reference = models.CharField(max_length=100, blank=True)
    itax_declaration = models.FileField(upload_to='compliance/payroll/paye/', blank=True, null=True)
    
    # Payment
    payment_made = models.BooleanField(default=False)
    payment_date = models.DateField(blank=True, null=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    payment_receipt = models.FileField(upload_to='compliance/payroll/paye/receipts/', blank=True, null=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'PAYE Remittance'
        verbose_name_plural = 'PAYE Remittances'
        ordering = ['-due_date']
    
    def __str__(self):
        return f"PAYE {self.payroll_period.payroll_month.strftime('%B %Y')} - KES {self.paye_amount}"


class AffordableHousingLevyRemittance(models.Model):
    """
    Affordable Housing Levy remittance tracking
    """
    payroll_period = models.OneToOneField(PayrollPeriod, on_delete=models.CASCADE, related_name='ahl_remittance')
    
    ahl_amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='AHL Amount')
    ahl_rate = models.DecimalField(max_digits=5, decimal_places=2, default=1.5, help_text='Percentage rate')
    
    # Due date is 9th working day after month end
    due_date = models.DateField()
    
    # iTax filing
    filed_on_itax = models.BooleanField(default=False)
    filing_date = models.DateField(blank=True, null=True)
    filing_reference = models.CharField(max_length=100, blank=True)
    itax_declaration = models.FileField(upload_to='compliance/payroll/ahl/', blank=True, null=True)
    
    # Payment
    payment_made = models.BooleanField(default=False)
    payment_date = models.DateField(blank=True, null=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    payment_receipt = models.FileField(upload_to='compliance/payroll/ahl/receipts/', blank=True, null=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Affordable Housing Levy Remittance'
        verbose_name_plural = 'Affordable Housing Levy Remittances'
        ordering = ['-due_date']
    
    def __str__(self):
        return f"AHL {self.payroll_period.payroll_month.strftime('%B %Y')} - KES {self.ahl_amount}"


class SocialHealthInsuranceRemittance(models.Model):
    """
    Social Health Insurance Fund (SHIF) remittance tracking
    """
    payroll_period = models.OneToOneField(PayrollPeriod, on_delete=models.CASCADE, related_name='shif_remittance')
    
    shif_amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='SHIF Amount')
    
    due_date = models.DateField()
    
    # Filing
    filed = models.BooleanField(default=False)
    filing_date = models.DateField(blank=True, null=True)
    filing_reference = models.CharField(max_length=100, blank=True)
    filing_document = models.FileField(upload_to='compliance/payroll/shif/', blank=True, null=True)
    
    # Payment
    payment_made = models.BooleanField(default=False)
    payment_date = models.DateField(blank=True, null=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    payment_receipt = models.FileField(upload_to='compliance/payroll/shif/receipts/', blank=True, null=True)
    
    remittance_schedule = models.FileField(upload_to='compliance/payroll/shif/schedules/', blank=True, null=True, help_text='Employee remittance schedule')
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Social Health Insurance Remittance'
        verbose_name_plural = 'Social Health Insurance Remittances'
        ordering = ['-due_date']
    
    def __str__(self):
        return f"SHIF {self.payroll_period.payroll_month.strftime('%B %Y')} - KES {self.shif_amount}"


# ============================================================================
# 13. RECORD KEEPING, AUDIT READINESS, AND COMPLIANCE CALENDAR
# ============================================================================

class ComplianceObligation(models.Model):
    """
    Master compliance register of all obligations
    """
    FREQUENCY_CHOICES = [
        ('ONCE', 'One-Time'),
        ('DAILY', 'Daily'),
        ('WEEKLY', 'Weekly'),
        ('MONTHLY', 'Monthly'),
        ('QUARTERLY', 'Quarterly'),
        ('ANNUALLY', 'Annually'),
        ('AS_NEEDED', 'As Needed'),
    ]
    
    REGULATOR_CHOICES = [
        ('BRS', 'Business Registration Service'),
        ('KRA', 'Kenya Revenue Authority'),
        ('LANDS', 'Ministry of Lands'),
        ('EARB', 'Estate Agents Registration Board'),
        ('NCA', 'National Construction Authority'),
        ('NEMA', 'National Environment Management Authority'),
        ('COUNTY', 'County Government'),
        ('FRC', 'Financial Reporting Centre'),
        ('ODPC', 'Office of Data Protection Commissioner'),
        ('MOL', 'Ministry of Labour'),
        ('INTERNAL', 'Internal Control'),
        ('OTHER', 'Other'),
    ]
    
    RISK_LEVEL = [
        ('LOW', 'Low Risk'),
        ('MEDIUM', 'Medium Risk'),
        ('HIGH', 'High Risk'),
        ('CRITICAL', 'Critical'),
    ]
    
    obligation_name = models.CharField(max_length=200)
    obligation_description = models.TextField()
    
    regulator = models.CharField(max_length=20, choices=REGULATOR_CHOICES)
    legal_basis = models.TextField(help_text='Act, regulation, or requirement')
    
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES)
    risk_level = models.CharField(max_length=10, choices=RISK_LEVEL, default='MEDIUM')
    
    # Evidence and ownership
    evidence_required = models.TextField(help_text='What evidence/documents are needed')
    responsible_person = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='compliance_obligations')
    backup_person = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='backup_obligations')
    
    # Calendar tracking
    next_due_date = models.DateField(blank=True, null=True)
    reminder_days_before = models.IntegerField(default=7, help_text='Days before due date to send reminder')
    
    is_active = models.BooleanField(default=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='obligations_created')
    
    class Meta:
        verbose_name = 'Compliance Obligation'
        verbose_name_plural = 'Compliance Register'
        ordering = ['next_due_date', 'risk_level']
    
    def __str__(self):
        return f"{self.obligation_name} - {self.get_frequency_display()}"


class ComplianceMonthlySignOff(models.Model):
    """
    Monthly compliance meeting sign-off
    """
    meeting_date = models.DateField()
    meeting_month = models.DateField(help_text='Month being reviewed')
    meeting_reference = models.CharField(max_length=100, unique=True)
    
    attendees = models.TextField(help_text='List of attendees')
    
    meeting_minutes = models.FileField(upload_to='compliance/meetings/')
    
    # Sign-off tracking
    all_items_reviewed = models.BooleanField(default=False)
    issues_identified = models.TextField(blank=True)
    action_items = models.TextField(blank=True)
    
    signed_off_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='compliance_signoffs')
    sign_off_date = models.DateField(blank=True, null=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Monthly Compliance Sign-Off'
        verbose_name_plural = 'Monthly Compliance Sign-Offs'
        ordering = ['-meeting_month']
    
    def __str__(self):
        return f"Compliance Meeting - {self.meeting_month.strftime('%B %Y')}"


class ComplianceTaskExecution(models.Model):
    """
    Individual compliance task execution and evidence
    """
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('OVERDUE', 'Overdue'),
        ('WAIVED', 'Waived'),
    ]
    
    obligation = models.ForeignKey(ComplianceObligation, on_delete=models.CASCADE, related_name='executions')
    
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
    # Execution tracking
    started_date = models.DateField(blank=True, null=True)
    completed_date = models.DateField(blank=True, null=True)
    
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='assigned_tasks')
    completed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='completed_tasks')
    
    # Evidence
    evidence_document = models.FileField(upload_to='compliance/evidence/', blank=True, null=True)
    evidence_notes = models.TextField(blank=True)
    
    # Sign-off
    signed_off = models.BooleanField(default=False)
    signed_off_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='task_signoffs')
    sign_off_date = models.DateField(blank=True, null=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Compliance Task Execution'
        verbose_name_plural = 'Compliance Task Executions'
        ordering = ['due_date', 'status']
        indexes = [
            models.Index(fields=['due_date', 'status']),
            models.Index(fields=['obligation', 'due_date']),
        ]
    
    def __str__(self):
        return f"{self.obligation.obligation_name} - Due: {self.due_date}"


class AuditFolder(models.Model):
    """
    Audit-ready folder structure for regulator evidence
    """
    REGULATOR_CHOICES = [
        ('BRS', 'Business Registration Service'),
        ('KRA', 'Kenya Revenue Authority'),
        ('LANDS', 'Ministry of Lands'),
        ('EARB', 'Estate Agents Registration Board'),
        ('NCA', 'National Construction Authority'),
        ('NEMA', 'National Environment Management Authority'),
        ('COUNTY', 'County Government'),
        ('FRC', 'Financial Reporting Centre'),
        ('ODPC', 'Office of Data Protection Commissioner'),
        ('MOL', 'Ministry of Labour'),
        ('SAFETY', 'Workplace Safety'),
        ('OTHER', 'Other'),
    ]
    
    folder_name = models.CharField(max_length=200)
    regulator = models.CharField(max_length=20, choices=REGULATOR_CHOICES)
    folder_path = models.CharField(max_length=500, help_text='Physical or digital folder location')
    
    description = models.TextField(help_text='What this folder contains')
    
    document_types = models.TextField(help_text='Types of documents stored')
    retention_period = models.CharField(max_length=100, help_text='How long to retain documents')
    
    # Completeness check
    is_complete = models.BooleanField(default=False)
    last_reviewed_date = models.DateField(blank=True, null=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    is_active = models.BooleanField(default=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Audit Folder'
        verbose_name_plural = 'Audit Folders'
        ordering = ['regulator', 'folder_name']
    
    def __str__(self):
        return f"{self.get_regulator_display()} - {self.folder_name}"


class ComplianceCalendar(models.Model):
    """
    Compliance calendar for recurring high-risk filings
    """
    FILING_TYPE = [
        ('ANNUAL_RETURN', 'Annual Company Return (BRS)'),
        ('BO_UPDATE', 'Beneficial Ownership Update (BRS)'),
        ('PAYE', 'Monthly PAYE Remittance (KRA)'),
        ('AHL', 'Monthly Affordable Housing Levy (KRA)'),
        ('VAT', 'Monthly VAT Filing (KRA)'),
        ('CIT', 'Corporate Income Tax (KRA)'),
        ('COUNTY_PERMIT', 'County Business Permit Renewal'),
        ('EARB_RENEWAL', 'EARB Practising Certificate Renewal'),
        ('OSH_AUDIT', 'OSH Annual Audit'),
        ('OTHER', 'Other Filing'),
    ]
    
    filing_type = models.CharField(max_length=30, choices=FILING_TYPE)
    filing_description = models.TextField()
    
    period_covered = models.DateField(help_text='Period or year covered')
    due_date = models.DateField()
    
    obligation = models.ForeignKey(ComplianceObligation, on_delete=models.SET_NULL, null=True, blank=True, related_name='calendar_entries')
    
    # Reminder tracking
    reminder_sent = models.BooleanField(default=False)
    reminder_date = models.DateField(blank=True, null=True)
    
    # Completion tracking
    completed = models.BooleanField(default=False)
    completion_date = models.DateField(blank=True, null=True)
    completion_reference = models.CharField(max_length=100, blank=True)
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Compliance Calendar Entry'
        verbose_name_plural = 'Compliance Calendar'
        ordering = ['due_date']
        indexes = [
            models.Index(fields=['due_date', 'completed']),
            models.Index(fields=['filing_type', 'period_covered']),
        ]
    
    def __str__(self):
        return f"{self.get_filing_type_display()} - Due: {self.due_date}"


