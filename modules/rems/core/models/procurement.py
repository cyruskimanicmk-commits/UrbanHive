"""
Procurement, logistics, and vendor rules.
"""
import uuid
from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.conf import settings
from .party import VendorProfile


class PurchaseRequest(models.Model):
    """
    Purchase request referencing budget line and business purpose.
    """
    
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("ordered", "Ordered"),
        ("received", "Received"),
        ("cancelled", "Cancelled"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request_number = models.CharField(max_length=50, unique=True, db_index=True)
    
    # Budget and purpose
    budget_line = models.CharField(max_length=100, db_index=True)
    business_purpose = models.TextField()
    project = models.ForeignKey(
        "core.Project",
        on_delete=models.CASCADE,
        related_name="purchase_requests",
        null=True,
        blank=True
    )
    
    # Request details
    items = models.JSONField(default=list, blank=True)  # List of items
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Approval
    approving_manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="approved_purchase_requests"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Competitive quoting
    requires_competitive_quote = models.BooleanField(default=True)
    competitive_quotes_received = models.IntegerField(default=0)
    competitive_quote_exception = models.BooleanField(default=False)
    competitive_quote_exception_reason = models.TextField(blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_purchase_requests"
    )
    
    class Meta:
        db_table = "purchase_requests"
        indexes = [
            models.Index(fields=["request_number"]),
            models.Index(fields=["status"]),
            models.Index(fields=["budget_line"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Purchase Request {self.request_number}"
    
    def save(self, *args, **kwargs):
        """Auto-generate request number."""
        if not self.request_number:
            self.request_number = f"PR-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)
    
    def qualifies_for_competitive_quote(self):
        """Check if request qualifies for competitive quoting."""
        # Example: requests over certain amount require competitive quotes
        threshold = Decimal("50000")  # 50,000 KES
        return self.total_amount >= threshold


class VendorQuote(models.Model):
    """
    Vendor quote for competitive quoting.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    purchase_request = models.ForeignKey(
        PurchaseRequest,
        on_delete=models.CASCADE,
        related_name="quotes"
    )
    vendor = models.ForeignKey(
        VendorProfile,
        on_delete=models.PROTECT,
        related_name="quotes"
    )
    
    # Quote details
    quote_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    quote_document = models.URLField(blank=True)
    quote_valid_until = models.DateField(null=True, blank=True)
    
    # Status
    is_selected = models.BooleanField(default=False)
    
    # Metadata
    received_at = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "vendor_quotes"
        indexes = [
            models.Index(fields=["purchase_request", "is_selected"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Quote from {self.vendor} - {self.quote_amount} {self.currency}"


class LogisticsAsset(models.Model):
    """
    Vehicles, field schedules, fuel, and site activation assets.
    """
    
    ASSET_TYPES = [
        ("vehicle", "Vehicle"),
        ("equipment", "Equipment"),
        ("fuel", "Fuel"),
        ("site_activation", "Site Activation"),
        ("other", "Other"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset_type = models.CharField(max_length=50, choices=ASSET_TYPES)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    
    # Vehicle-specific
    registration_number = models.CharField(max_length=50, blank=True)
    make = models.CharField(max_length=100, blank=True)
    model = models.CharField(max_length=100, blank=True)
    
    # Tracking
    is_tracked = models.BooleanField(default=False)
    current_location = models.CharField(max_length=255, blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_assets"
    )
    
    # Status
    is_active = models.BooleanField(default=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "logistics_assets"
        indexes = [
            models.Index(fields=["asset_type"]),
            models.Index(fields=["is_active"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.get_asset_type_display()}: {self.name}"


class AssetUsage(models.Model):
    """
    Asset usage tracking and reconciliation.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.ForeignKey(
        LogisticsAsset,
        on_delete=models.CASCADE,
        related_name="usage_records"
    )
    
    # Usage details
    usage_date = models.DateField()
    usage_type = models.CharField(max_length=50)  # e.g., "fuel", "maintenance", "field_visit"
    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))]
    )
    unit = models.CharField(max_length=20, blank=True)  # e.g., "liters", "hours", "km"
    cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Purpose
    business_purpose = models.TextField(blank=True)
    project = models.ForeignKey(
        "core.Project",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="asset_usage"
    )
    
    # Reconciliation
    is_reconciled = models.BooleanField(default=False)
    reconciled_at = models.DateTimeField(null=True, blank=True)
    reconciled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reconciled_asset_usage"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_asset_usage"
    )
    
    class Meta:
        db_table = "asset_usage"
        indexes = [
            models.Index(fields=["asset", "usage_date"]),
            models.Index(fields=["is_reconciled"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.asset} - {self.usage_date} - {self.usage_type}"


class FieldSchedule(models.Model):
    """
    Field schedule for site visits and activities.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    staff = models.ForeignKey(
        "core.StaffProfile",
        on_delete=models.CASCADE,
        related_name="field_schedules"
    )
    
    # Schedule details
    schedule_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    location = models.CharField(max_length=255)
    activity_type = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    
    # Project/parcel reference
    project = models.ForeignKey(
        "core.Project",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="field_schedules"
    )
    parcel = models.ForeignKey(
        "core.Parcel",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="field_schedules"
    )
    
    # Asset assignment
    vehicle = models.ForeignKey(
        LogisticsAsset,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="field_schedules"
    )
    
    # Status
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    completion_notes = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_field_schedules"
    )
    
    class Meta:
        db_table = "field_schedules"
        indexes = [
            models.Index(fields=["staff", "schedule_date"]),
            models.Index(fields=["is_completed"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.staff} - {self.schedule_date} - {self.activity_type}"





