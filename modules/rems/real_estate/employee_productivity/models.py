from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid

User = get_user_model()

class BaseModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

class Session(BaseModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)
    device_id = models.CharField(max_length=255)
    ip_address = models.GenericIPAddressField()
    app_version = models.CharField(max_length=50)
    auth_method = models.CharField(max_length=50)  # e.g., 'mfa', 'password'

    class Meta:
        indexes = [
            models.Index(fields=['user', 'started_at']),
        ]
        app_label = "employee_productivity"

class WorkItem(BaseModel):
    ANCHOR_TYPES = [
        ('Lead', 'Lead'),
        ('Deal', 'Deal'),
        ('Listing', 'Listing'),
        ('Reconciliation', 'Reconciliation'),
        ('ProcurementRequest', 'ProcurementRequest'),
        ('TitleSearchCase', 'TitleSearchCase'),
        ('PayrollRun', 'PayrollRun'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    anchor_id = models.PositiveIntegerField()
    anchor_type = models.CharField(max_length=50, choices=ANCHOR_TYPES)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=50, default='created')  # created, started, paused, completed

    class Meta:
        indexes = [
            models.Index(fields=['user', 'anchor_type', 'anchor_id']),
        ]
        unique_together = ('user', 'anchor_id', 'anchor_type')
        app_label = "employee_productivity"

class TaskEvent(BaseModel):
    EVENT_TYPES = [
        ('created', 'Created'),
        ('started', 'Started'),
        ('paused', 'Paused'),
        ('completed', 'Completed'),
    ]

    work_item = models.ForeignKey(WorkItem, on_delete=models.CASCADE)
    event_type = models.CharField(max_length=50, choices=EVENT_TYPES)
    timestamp = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=['work_item', 'timestamp']),
        ]
        app_label = "employee_productivity"

class Approval(BaseModel):
    DECISIONS = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    workflow_id = models.UUIDField()
    requested_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='requested_approvals')
    decided_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='decided_approvals')
    decision = models.CharField(max_length=50, choices=DECISIONS, default='pending')
    affected_record_ids = models.JSONField()  # List of record IDs
    affected_record_types = models.JSONField()  # List of record types
    notes = models.TextField(blank=True)
    requested_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['workflow_id']),
            models.Index(fields=['decision']),
        ]
        app_label = "employee_productivity"

class Shift(BaseModel):
    WORK_MODES = [
        ('Office', 'Office'),
        ('Field', 'Field'),
        ('Remote', 'Remote'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)
    work_mode = models.CharField(max_length=50, choices=WORK_MODES)
    assignment_scope = models.CharField(max_length=255, blank=True)  # e.g., 'County:Machakos'

    class Meta:
        indexes = [
            models.Index(fields=['user', 'started_at']),
        ]
        app_label = "employee_productivity"

class UnattributedTime(BaseModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField()
    context_notes = models.TextField(blank=True)  # User supplied notes if required

    class Meta:
        indexes = [
            models.Index(fields=['user', 'started_at']),
        ]
        app_label = "employee_productivity"

class TelemetryEvent(BaseModel):
    # Unified event store
    event_type = models.CharField(max_length=100)  # e.g., 'SessionStarted_v1_0_0'
    correlation_id = models.UUIDField()
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    payload = models.JSONField()  # Event data
    version = models.CharField(max_length=20)  # Schema version
    processed = models.BooleanField(default=False)  # For idempotency

    class Meta:
        indexes = [
            models.Index(fields=['event_type', 'correlation_id']),
            models.Index(fields=['user', 'created_at']),
        ]
        app_label = "employee_productivity"

class Export(BaseModel):
    EXPORT_TYPES = [
        ('pdf', 'PDF'),
        ('excel', 'Excel'),
    ]

    report_run = models.ForeignKey('ReportRun', on_delete=models.CASCADE)
    export_type = models.CharField(max_length=50, choices=EXPORT_TYPES)
    file_path = models.CharField(max_length=500)
    signature = models.TextField()  # Digital signature for integrity
    accessed_by = models.ForeignKey(User, on_delete=models.CASCADE)

    class Meta:
        indexes = [
            models.Index(fields=['report_run', 'export_type']),
        ]
        app_label = "employee_productivity"

class ReportRun(BaseModel):
    REPORT_TYPES = [
        ('daily_integrity', 'Daily Operations Integrity Report'),
        ('daily_productivity', 'Daily Productivity Report'),
        ('weekly_trends', 'Weekly Trend Brief'),
        ('monthly_action', 'Monthly Management Action Pack'),
    ]

    report_type = models.CharField(max_length=50, choices=REPORT_TYPES)
    run_date = models.DateField()
    status = models.CharField(max_length=50, default='running')  # running, completed, failed
    data = models.JSONField()  # Report data
    recommendations = models.JSONField(null=True, blank=True)  # For action pack

    class Meta:
        indexes = [
            models.Index(fields=['report_type', 'run_date']),
        ]
        app_label = "employee_productivity"
