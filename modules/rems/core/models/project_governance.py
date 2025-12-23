"""Project lifecycle governance models."""
import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone


class ProjectStateHistory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey("core.Project", on_delete=models.CASCADE, related_name="state_history")
    from_state = models.CharField(max_length=20, blank=True)
    to_state = models.CharField(max_length=20)
    reason = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="project_state_changes",
    )
    occurred_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "project_state_history"
        ordering = ["-occurred_at"]
        indexes = [models.Index(fields=["project", "-occurred_at"], name="psh_proj_occur_idx")]
        app_label = "core"


class ClosurePack(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey("core.Project", on_delete=models.CASCADE, related_name="closure_packs")
    status = models.CharField(
        max_length=20,
        choices=[("in_progress", "In Progress"), ("completed", "Completed"), ("cancelled", "Cancelled")],
        default="in_progress",
    )
    started_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="started_closure_packs",
    )
    started_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "closure_packs"
        ordering = ["-started_at"]
        app_label = "core"


class ClosureTask(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    closure_pack = models.ForeignKey(ClosurePack, on_delete=models.CASCADE, related_name="tasks")
    task_type = models.CharField(
        max_length=50,
        choices=[
            ("inventory_reco", "Inventory Reconciliation"),
            ("finance_reco", "Finance Reconciliation"),
            ("commission_settlement", "Commission Settlement"),
            ("final_reports", "Final Reports"),
            ("docs_check", "Document Completeness Check"),
        ],
    )
    status = models.CharField(
        max_length=20, choices=[("pending", "Pending"), ("completed", "Completed"), ("failed", "Failed")], default="pending"
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="closure_tasks",
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "closure_tasks"
        app_label = "core"


class ClosureApproval(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    closure_pack = models.ForeignKey(ClosurePack, on_delete=models.CASCADE, related_name="approvals")
    role_required = models.CharField(max_length=20, choices=[("Finance", "Finance"), ("Legal", "Legal")])
    status = models.CharField(
        max_length=20, choices=[("pending", "Pending"), ("approve", "Approve"), ("reject", "Reject")], default="pending"
    )
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="closure_approvals",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    comment = models.TextField(blank=True)

    class Meta:
        db_table = "closure_approvals"
        app_label = "core"


class AuditEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="core_audit_events",
        related_query_name="core_audit_event",
    )
    actor_type = models.CharField(max_length=50, blank=True)
    object_type = models.CharField(max_length=50)
    object_id = models.CharField(max_length=100)
    action = models.CharField(max_length=100)
    data = models.JSONField(default=dict, blank=True)
    occurred_at = models.DateTimeField(default=timezone.now)
    immutable = models.BooleanField(default=True)

    class Meta:
        db_table = "audit_events"
        ordering = ["-occurred_at"]
        indexes = [models.Index(fields=["object_type", "object_id", "-occurred_at"], name="audit_obj_idx")]
        app_label = "core"
