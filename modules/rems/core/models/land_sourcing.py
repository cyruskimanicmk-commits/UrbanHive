"""
Land sourcing and acquisition rules.
Every acquisition must start with a Sourcing Case.
"""
import uuid
from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.conf import settings
from .land_assets import Parcel


class SourcingCase(models.Model):
    """
    Sourcing Case - required starting point for every acquisition.
    Contains market rationale, comparable sales, and risks.
    """
    
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("under_review", "Under Review"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    case_number = models.CharField(max_length=50, unique=True, db_index=True)
    
    # Parcel reference (created after approval)
    parcel = models.OneToOneField(
        Parcel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sourcing_case"
    )
    
    # Market rationale
    market_rationale = models.TextField()
    comparable_sales = models.JSONField(default=list, blank=True)  # List of comparable sales data
    market_analysis = models.TextField(blank=True)
    
    # Risk assessment
    risks = models.JSONField(default=list, blank=True)  # List of identified risks
    risk_mitigation = models.TextField(blank=True)
    
    # Financials
    proposed_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    estimated_acquisition_costs = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    
    # Location
    location_description = models.TextField()
    county = models.CharField(max_length=100)
    sub_county = models.CharField(max_length=100, blank=True)
    ward = models.CharField(max_length=100, blank=True)
    
    # Broker engagement
    broker_engaged = models.BooleanField(default=False)
    broker_agreement_written = models.BooleanField(default=False)
    broker_commission_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))]
    )
    broker_commission_approved = models.BooleanField(default=False)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    
    # Ownership
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_sourcing_cases"
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_sourcing_cases"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = "sourcing_cases"
        indexes = [
            models.Index(fields=["case_number"]),
            models.Index(fields=["status"]),
            models.Index(fields=["created_by"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Sourcing Case {self.case_number}"
    
    def save(self, *args, **kwargs):
        """Auto-generate case number if not set."""
        if not self.case_number:
            self.case_number = f"SC-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)


class AcquisitionWorkflow(models.Model):
    """
    Acquisition workflow tracking from sourcing to completion.
    """
    
    STATUS_CHOICES = [
        ("sourcing", "Sourcing"),
        ("offer_letter", "Offer Letter"),
        ("deposit_payment", "Deposit Payment"),
        ("due_diligence", "Due Diligence"),
        ("completion_payment", "Completion Payment"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sourcing_case = models.OneToOneField(
        SourcingCase,
        on_delete=models.CASCADE,
        related_name="acquisition_workflow"
    )
    
    # Workflow status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="sourcing")
    
    # Offer letter
    offer_letter_sent = models.BooleanField(default=False)
    offer_letter_sent_at = models.DateTimeField(null=True, blank=True)
    offer_letter_document = models.URLField(blank=True)
    
    # Deposit payment
    deposit_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))]
    )
    deposit_paid = models.BooleanField(default=False)
    deposit_paid_at = models.DateTimeField(null=True, blank=True)
    deposit_receipt = models.CharField(max_length=100, blank=True)
    
    # Due diligence
    due_diligence_checklist_complete = models.BooleanField(default=False)
    due_diligence_documents_uploaded = models.BooleanField(default=False)
    due_diligence_legal_signoff = models.BooleanField(default=False)
    due_diligence_legal_signoff_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="legal_signoffs"
    )
    due_diligence_legal_signoff_at = models.DateTimeField(null=True, blank=True)
    
    # Completion payment
    completion_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))]
    )
    completion_paid = models.BooleanField(default=False)
    completion_paid_at = models.DateTimeField(null=True, blank=True)
    completion_receipt = models.CharField(max_length=100, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = "acquisition_workflows"
        indexes = [
            models.Index(fields=["status"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Acquisition Workflow for {self.sourcing_case}"
    
    def can_proceed_to_due_diligence(self):
        """Check if can proceed to due diligence."""
        return self.offer_letter_sent and self.deposit_paid
    
    def can_proceed_to_completion(self):
        """Check if can proceed to completion payment."""
        return (
            self.due_diligence_checklist_complete and
            self.due_diligence_documents_uploaded and
            self.due_diligence_legal_signoff
        )


class BrokerEngagement(models.Model):
    """
    Broker engagement tracking with written agreements and commission approval.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sourcing_case = models.ForeignKey(
        SourcingCase,
        on_delete=models.CASCADE,
        related_name="broker_engagements"
    )
    
    # Broker details
    broker_name = models.CharField(max_length=255)
    broker_contact = models.CharField(max_length=255)
    broker_email = models.EmailField(blank=True)
    broker_phone = models.CharField(max_length=20, blank=True)
    
    # Agreement
    agreement_written = models.BooleanField(default=False)
    agreement_document = models.URLField(blank=True)
    agreement_date = models.DateField(null=True, blank=True)
    
    # Commission
    commission_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    commission_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))]
    )
    commission_pre_approved = models.BooleanField(default=False)
    commission_pre_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_commissions"
    )
    commission_pre_approved_at = models.DateTimeField(null=True, blank=True)
    
    # Payment
    commission_paid = models.BooleanField(default=False)
    commission_paid_at = models.DateTimeField(null=True, blank=True)
    proof_of_service = models.URLField(blank=True)  # Required for payment
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "broker_engagements"
        app_label = "core"
    
    def __str__(self):
        return f"Broker: {self.broker_name} - {self.sourcing_case}"
    
    def can_pay_commission(self):
        """Check if commission can be paid."""
        return (
            self.agreement_written and
            self.commission_pre_approved and
            self.proof_of_service
        )


class AcquisitionCost(models.Model):
    """
    Acquisition costs posted to parcel level cost ledger immediately.
    """
    
    COST_TYPES = [
        ("broker_commission", "Broker Commission"),
        ("legal_fees", "Legal Fees"),
        ("survey_fees", "Survey Fees"),
        ("search_fees", "Search Fees"),
        ("stamp_duty", "Stamp Duty"),
        ("registration_fees", "Registration Fees"),
        ("other", "Other"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sourcing_case = models.ForeignKey(
        SourcingCase,
        on_delete=models.CASCADE,
        related_name="acquisition_costs"
    )
    parcel = models.ForeignKey(
        Parcel,
        on_delete=models.CASCADE,
        related_name="acquisition_costs",
        null=True,
        blank=True
    )
    
    cost_type = models.CharField(max_length=50, choices=COST_TYPES)
    description = models.TextField(blank=True)
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Posted to cost ledger
    posted_to_ledger = models.BooleanField(default=False)
    posted_at = models.DateTimeField(null=True, blank=True)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="posted_acquisition_costs"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_acquisition_costs"
    )
    
    class Meta:
        db_table = "acquisition_costs"
        indexes = [
            models.Index(fields=["parcel"]),
            models.Index(fields=["posted_to_ledger"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.get_cost_type_display()} - {self.amount} {self.currency}"
    
    def post_to_ledger(self, user):
        """Post cost to parcel level cost ledger."""
        if not self.parcel:
            raise ValueError("Parcel must be set before posting to ledger")
        
        # Create cost ledger entry
        from .finance import CostLedgerEntry
        CostLedgerEntry.objects.create(
            parcel=self.parcel,
            cost_code=self.cost_type,
            description=self.description,
            amount=self.amount,
            currency=self.currency,
            posted_by=user
        )
        
        self.posted_to_ledger = True
        from django.utils import timezone
        self.posted_at = timezone.now()
        self.posted_by = user
        self.save()

