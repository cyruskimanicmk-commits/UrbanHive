"""
Title Search Request workflow for Kenya land law compliance.
Implements official search request flow with case management, payment, and document delivery.
"""
import uuid
from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from django.conf import settings
from .land_assets import Parcel, Plot
from .party import Party


class TitleSearchRequest(models.Model):
    """
    Title Search Request - collects title number, buyer details, consent, and payment.
    Under Kenya land law, an official search gives register entries and certified copies.
    """
    
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("payment_pending", "Payment Pending"),
        ("payment_received", "Payment Received"),
        ("submitted", "Submitted to Registry"),
        ("processing", "Processing"),
        ("completed", "Completed"),
        ("failed", "Failed"),
        ("cancelled", "Cancelled"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    case_number = models.CharField(max_length=50, unique=True, db_index=True)
    
    # Title reference
    title_number = models.CharField(max_length=150, db_index=True)
    registry_section = models.CharField(max_length=100, blank=True)
    parcel = models.ForeignKey(
        Parcel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="title_search_requests"
    )
    plot = models.ForeignKey(
        Plot,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="title_search_requests"
    )
    
    # Buyer/Requestor details
    requestor = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="title_search_requests"
    )
    requestor_name = models.CharField(max_length=255)
    requestor_email = models.EmailField()
    requestor_phone = models.CharField(max_length=20)
    requestor_id_number = models.CharField(max_length=50, blank=True)
    
    # Consent
    consent_granted = models.BooleanField(default=False)
    consent_granted_at = models.DateTimeField(null=True, blank=True)
    consent_ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    # Payment
    official_search_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))],
        help_text="Prescribed official search fee from regulations"
    )
    service_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
        help_text="Transparent service fee for assisted handling"
    )
    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    payment_reference = models.CharField(max_length=100, blank=True)
    payment_confirmed = models.BooleanField(default=False)
    payment_confirmed_at = models.DateTimeField(null=True, blank=True)
    
    # Official search certificate
    official_certificate_url = models.URLField(blank=True)
    official_certificate_file = models.FileField(
        upload_to="title_search_certificates/",
        blank=True,
        null=True
    )
    certificate_verified = models.BooleanField(default=False)
    certificate_verified_at = models.DateTimeField(null=True, blank=True)
    certificate_verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_title_certificates"
    )
    
    # Status tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    submitted_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Assisted workflow (if direct government API unavailable)
    is_assisted = models.BooleanField(default=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_title_searches"
    )
    processing_notes = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_title_searches"
    )
    
    class Meta:
        db_table = "title_search_requests"
        indexes = [
            models.Index(fields=["case_number"]),
            models.Index(fields=["title_number"]),
            models.Index(fields=["status"]),
            models.Index(fields=["requestor"]),
            models.Index(fields=["payment_confirmed"]),
            models.Index(fields=["certificate_verified"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Title Search {self.case_number} - {self.title_number}"
    
    def save(self, *args, **kwargs):
        """Auto-generate case number and calculate total."""
        if not self.case_number:
            self.case_number = f"TS-{uuid.uuid4().hex[:8].upper()}"
        
        if not self.total_amount:
            self.total_amount = self.official_search_fee + self.service_fee
        
        super().save(*args, **kwargs)
    
    def can_proceed_to_contract(self):
        """Check if title search is complete and verified, allowing contract generation."""
        return (
            self.status == "completed" and
            self.certificate_verified and
            self.official_certificate_url or self.official_certificate_file
        )
    
    def block_sales_progression(self):
        """Check if this request blocks sales progression."""
        return not self.can_proceed_to_contract()


class TitleSearchCase(models.Model):
    """
    Case record for title search request tracking.
    Every title search request generates a case record.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    search_request = models.OneToOneField(
        TitleSearchRequest,
        on_delete=models.CASCADE,
        related_name="case"
    )
    
    # Case tracking
    case_status = models.CharField(
        max_length=50,
        choices=[
            ("open", "Open"),
            ("in_progress", "In Progress"),
            ("awaiting_certificate", "Awaiting Certificate"),
            ("certificate_received", "Certificate Received"),
            ("closed", "Closed"),
        ],
        default="open"
    )
    
    # Timeline
    opened_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    
    # Notes
    internal_notes = models.TextField(blank=True)
    
    class Meta:
        db_table = "title_search_cases"
        app_label = "core"
    
    def __str__(self):
        return f"Case for {self.search_request.case_number}"


class TitleSearchAuditEvent(models.Model):
    """
    Immutable audit event for title search actions.
    """
    
    ACTION_TYPES = [
        ("created", "Created"),
        ("payment_received", "Payment Received"),
        ("submitted", "Submitted"),
        ("certificate_uploaded", "Certificate Uploaded"),
        ("certificate_verified", "Certificate Verified"),
        ("status_changed", "Status Changed"),
        ("assigned", "Assigned"),
        ("notes_updated", "Notes Updated"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    search_request = models.ForeignKey(
        TitleSearchRequest,
        on_delete=models.CASCADE,
        related_name="audit_events"
    )
    
    action_type = models.CharField(max_length=50, choices=ACTION_TYPES)
    action_details = models.JSONField(default=dict, blank=True)
    
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="title_search_audit_actions"
    )
    performed_at = models.DateTimeField(auto_now_add=True)
    
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    class Meta:
        db_table = "title_search_audit_events"
        ordering = ["-performed_at"]
        indexes = [
            models.Index(fields=["search_request", "-performed_at"]),
            models.Index(fields=["action_type"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.get_action_type_display()} - {self.search_request.case_number}"





