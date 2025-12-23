"""
ExportJob Models with RBAC and Audit Logging.

Provides role-scoped exports with:
- Excel and CSV exports from REMS
- Controlled Google Sheets export connector
- RBAC enforcement and read-only sharing
- Immutable audit logs for all export operations
"""
import uuid
from datetime import datetime
from django.conf import settings
from django.db import models
from django.utils import timezone


class ExportFormat(models.TextChoices):
    """Export file formats."""
    CSV = "csv", "CSV"
    EXCEL = "excel", "Excel (XLSX)"
    JSON = "json", "JSON"
    PDF = "pdf", "PDF"
    GOOGLE_SHEETS = "google_sheets", "Google Sheets"


class ExportStatus(models.TextChoices):
    """Export job status."""
    PENDING = "pending", "Pending"
    PROCESSING = "processing", "Processing"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"
    EXPIRED = "expired", "Expired"


class ExportType(models.TextChoices):
    """Types of data exports."""
    LISTINGS = "listings", "Listings"
    LEADS = "leads", "Leads"
    DEALS = "deals", "Deals"
    PAYMENTS = "payments", "Payments"
    CAMPAIGNS = "campaigns", "Campaign Performance"
    FUNNEL = "funnel", "Funnel Report"
    RECONCILIATION = "reconciliation", "Reconciliation"
    AUDIT = "audit", "Audit Log"
    CUSTOM = "custom", "Custom Report"


class ExportJob(models.Model):
    """
    Auditable export job with RBAC enforcement.
    
    All exports are logged as immutable events.
    Google Sheets exports enforce read-only sharing.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Export details
    name = models.CharField(max_length=255)
    export_type = models.CharField(max_length=50, choices=ExportType.choices)
    export_format = models.CharField(max_length=20, choices=ExportFormat.choices)
    
    # Query parameters (what data to export)
    query_params = models.JSONField(
        default=dict,
        help_text="""Query parameters:
        {
            "date_from": "2024-01-01",
            "date_to": "2024-12-31",
            "listing_ids": [...],
            "location_ids": [...],
            "status": [...],
            "columns": [...]
        }
        """
    )
    
    # RBAC scope (inherited from user at export time)
    rbac_scope = models.JSONField(
        default=dict,
        help_text="""RBAC scope applied to export:
        {
            "counties": [...],
            "projects": [...],
            "departments": [...],
            "roles": [...]
        }
        """
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=ExportStatus.choices,
        default=ExportStatus.PENDING,
        db_index=True
    )
    
    # Processing
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    row_count = models.PositiveIntegerField(default=0)
    file_size_bytes = models.BigIntegerField(null=True, blank=True)
    
    # Output
    file_url = models.URLField(max_length=500, blank=True)
    file_expires_at = models.DateTimeField(null=True, blank=True)
    
    # For Google Sheets exports
    google_sheet_id = models.CharField(max_length=255, blank=True)
    google_sheet_url = models.URLField(max_length=500, blank=True)
    google_share_mode = models.CharField(
        max_length=20,
        choices=[
            ('private', 'Private'),
            ('view', 'View Only'),
            ('comment', 'Can Comment'),
        ],
        default='view'
    )
    google_share_with = models.JSONField(
        default=list,
        blank=True,
        help_text="Email addresses to share with"
    )
    
    # Error handling
    error_message = models.TextField(blank=True)
    
    # Requester
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='export_jobs'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Approval (for sensitive exports)
    requires_approval = models.BooleanField(default=False)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_exports'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = "export_jobs"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['export_type', 'status']),
            models.Index(fields=['requested_by', 'status']),
        ]
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.name} ({self.export_type}) - {self.status}"
    
    def is_sensitive(self) -> bool:
        """Determine if export contains sensitive data requiring approval."""
        sensitive_types = [
            ExportType.PAYMENTS,
            ExportType.AUDIT,
            ExportType.RECONCILIATION,
        ]
        return self.export_type in sensitive_types
    
    def mark_processing(self):
        """Mark export as processing."""
        self.status = ExportStatus.PROCESSING
        self.started_at = timezone.now()
        self.save(update_fields=['status', 'started_at'])
    
    def mark_completed(self, file_url: str, row_count: int, file_size: int = None):
        """Mark export as completed."""
        self.status = ExportStatus.COMPLETED
        self.completed_at = timezone.now()
        self.file_url = file_url
        self.row_count = row_count
        if file_size:
            self.file_size_bytes = file_size
        self.save()
    
    def mark_failed(self, error: str):
        """Mark export as failed."""
        self.status = ExportStatus.FAILED
        self.completed_at = timezone.now()
        self.error_message = error
        self.save(update_fields=['status', 'completed_at', 'error_message'])


class ExportAuditEvent(models.Model):
    """
    Immutable audit log for export operations.
    
    Logs every export attempt, download, and share action.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    export_job = models.ForeignKey(
        ExportJob,
        on_delete=models.CASCADE,
        related_name='audit_events'
    )
    
    event_type = models.CharField(
        max_length=50,
        choices=[
            ('requested', 'Export Requested'),
            ('approved', 'Export Approved'),
            ('rejected', 'Export Rejected'),
            ('processing', 'Processing Started'),
            ('completed', 'Processing Completed'),
            ('failed', 'Processing Failed'),
            ('downloaded', 'File Downloaded'),
            ('shared', 'Share Link Created'),
            ('accessed', 'Share Link Accessed'),
            ('revoked', 'Share Link Revoked'),
            ('expired', 'Export Expired'),
        ]
    )
    
    # Actor
    user_id = models.UUIDField(db_index=True)
    user_email = models.EmailField()
    
    # Context
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    # Event details
    details = models.JSONField(default=dict, blank=True)
    
    # Timestamp (immutable)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        db_table = "export_audit_events"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['export_job', 'event_type']),
            models.Index(fields=['user_id', 'created_at']),
        ]
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.event_type} for {self.export_job.name}"
    
    def save(self, *args, **kwargs):
        """Prevent updates to existing records (immutable)."""
        if self.pk:
            # Get original from database
            original = ExportAuditEvent.objects.filter(pk=self.pk).first()
            if original:
                raise ValueError("Export audit events are immutable")
        super().save(*args, **kwargs)


class ExportSchedule(models.Model):
    """
    Scheduled/recurring exports.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    name = models.CharField(max_length=255)
    export_type = models.CharField(max_length=50, choices=ExportType.choices)
    export_format = models.CharField(max_length=20, choices=ExportFormat.choices)
    
    # Query parameters
    query_params = models.JSONField(default=dict)
    
    # Schedule
    schedule_type = models.CharField(
        max_length=20,
        choices=[
            ('daily', 'Daily'),
            ('weekly', 'Weekly'),
            ('monthly', 'Monthly'),
        ]
    )
    schedule_time = models.TimeField()
    schedule_day = models.IntegerField(
        null=True,
        blank=True,
        help_text="Day of week (0-6) or day of month (1-31)"
    )
    timezone = models.CharField(max_length=50, default='Africa/Nairobi')
    
    # Delivery
    delivery_method = models.CharField(
        max_length=20,
        choices=[
            ('email', 'Email Attachment'),
            ('storage', 'Cloud Storage'),
            ('google_sheets', 'Google Sheets'),
        ]
    )
    delivery_recipients = models.JSONField(default=list)
    
    # Status
    is_active = models.BooleanField(default=True)
    last_run_at = models.DateTimeField(null=True, blank=True)
    next_run_at = models.DateTimeField(null=True, blank=True)
    
    # Owner
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='export_schedules'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "export_schedules"
        ordering = ['name']
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.name} ({self.schedule_type})"


class ShareLink(models.Model):
    """
    Shareable links for exports with access control.
    
    All access is logged to ExportAuditEvent.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    export_job = models.ForeignKey(
        ExportJob,
        on_delete=models.CASCADE,
        related_name='share_links'
    )
    
    # Link token (used in URL)
    token = models.CharField(max_length=64, unique=True, db_index=True)
    
    # Access control
    access_mode = models.CharField(
        max_length=20,
        choices=[
            ('view', 'View Only'),
            ('download', 'Can Download'),
        ],
        default='view'
    )
    password_hash = models.CharField(max_length=255, blank=True)
    
    # Restrictions
    allowed_emails = models.JSONField(
        default=list,
        blank=True,
        help_text="Restrict access to specific emails"
    )
    max_access_count = models.IntegerField(
        null=True,
        blank=True,
        help_text="Maximum number of accesses"
    )
    access_count = models.IntegerField(default=0)
    
    # Expiry
    expires_at = models.DateTimeField()
    
    # Status
    is_active = models.BooleanField(default=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='revoked_share_links'
    )
    
    # Creator
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_share_links'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "export_share_links"
        ordering = ['-created_at']
        app_label = "marketing"
    
    def __str__(self):
        return f"Share link for {self.export_job.name}"
    
    def is_valid(self) -> bool:
        """Check if share link is valid for access."""
        if not self.is_active:
            return False
        if self.revoked_at:
            return False
        if timezone.now() > self.expires_at:
            return False
        if self.max_access_count and self.access_count >= self.max_access_count:
            return False
        return True
    
    def record_access(self):
        """Record an access to this link."""
        self.access_count += 1
        self.save(update_fields=['access_count'])









