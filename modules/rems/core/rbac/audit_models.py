"""
Audit Logging Models for RBAC Operations.

Provides immutable audit records for all permission checks, role changes,
and sensitive operations within the system.
"""
import uuid
from django.db import models
from django.contrib.postgres.fields import JSONField as PostgresJSONField
from integration_layer.core.models.user import User


class RBACPermissionType(models.TextChoices):
    """Types of permission events."""
    AUTHORIZED_ACCESS = "authorized_access", "Authorized Access"
    UNAUTHORIZED_ATTEMPT = "unauthorized_attempt", "Unauthorized Attempt"
    APPROVAL_REQUIRED = "approval_required", "Approval Required"
    APPROVED_ACTION = "approved_action", "Approved Action Executed"
    ROLE_ASSIGNMENT = "role_assignment", "Role Assignment"
    ROLE_REVOCATION = "role_revocation", "Role Revocation"
    PERMISSION_MODIFICATION = "permission_modification", "Permission Modification"
    RESTRICTED_ACTION_BLOCKED = "restricted_action_blocked", "Restricted Action Blocked"


class RBACPermissionAuditLog(models.Model):
    """
    Immutable audit log for all RBAC permission checks and changes.
    
    This model provides a complete, tamper-proof audit trail of:
    - Every permission check (success and failure)
    - Role assignments and revocations
    - Permission modifications
    - Approval workflow actions
    - Data access attempts
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    
    # Event details
    event_type = models.CharField(
        max_length=50,
        choices=RBACPermissionType.choices,
        db_index=True
    )
    status = models.CharField(max_length=20)  # SUCCESS, DENIED, PENDING, etc.
    
    # User information
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,  # Never delete audit logs
        related_name="rbac_audit_logs",
        null=True,
        blank=True
    )
    user_email = models.EmailField(db_index=True)  # Redundant for immutability
    user_id_snapshot = models.UUIDField()  # Snapshot at time of event
    
    # Permission/Action details
    permission = models.CharField(max_length=255, db_index=True, blank=True)
    action = models.CharField(max_length=255, db_index=True, blank=True)
    resource = models.CharField(max_length=255, blank=True)
    resource_type = models.CharField(max_length=100, blank=True)
    resource_id = models.CharField(max_length=255, blank=True)
    
    # Role information (for role-related events)
    role_name = models.CharField(max_length=100, blank=True, db_index=True)
    target_user_email = models.EmailField(blank=True)  # For role assignments
    
    # Approval workflow
    approval_request_id = models.UUIDField(null=True, blank=True, db_index=True)
    approver_email = models.EmailField(blank=True)
    
    # Request metadata
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    request_path = models.CharField(max_length=500, blank=True)
    request_method = models.CharField(max_length=10, blank=True)
    
    # Additional context
    reason = models.TextField(blank=True)
    error_message = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    
    # Risk assessment
    risk_level = models.CharField(
        max_length=20,
        choices=[
            ("low", "Low"),
            ("medium", "Medium"),
            ("high", "High"),
            ("critical", "Critical")
        ],
        default="low",
        db_index=True
    )
    
    class Meta:
        db_table = "rbac_permission_audit_logs"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["-timestamp", "event_type"]),
            models.Index(fields=["user", "event_type"]),
            models.Index(fields=["permission", "status"]),
            models.Index(fields=["risk_level", "-timestamp"]),
        ]
        # Prevent modifications
        permissions = [
            ("view_audit_log", "Can view audit logs"),
            ("export_audit_log", "Can export audit logs"),
        ]
    
    def __str__(self):
        return f"{self.timestamp} - {self.event_type} - {self.user_email} - {self.status}"
    
    def save(self, *args, **kwargs):
        """Override save to prevent modifications after creation."""
        if self.pk:
            raise ValueError("Audit logs are immutable and cannot be modified")
        super().save(*args, **kwargs)
    
    def delete(self, *args, **kwargs):
        """Prevent deletion of audit logs."""
        raise ValueError("Audit logs cannot be deleted")
    
    @classmethod
    def log_authorized_access(cls, user, permission, resource, action, metadata=None):
        """Create audit log for authorized access."""
        return cls.objects.create(
            event_type=RBACPermissionType.AUTHORIZED_ACCESS,
            status="SUCCESS",
            user=user,
            user_email=user.email,
            user_id_snapshot=user.id,
            permission=permission,
            resource=resource,
            action=action,
            metadata=metadata or {},
            risk_level="low"
        )
    
    @classmethod
    def log_unauthorized_attempt(cls, user, permission, resource, action, error_message="", metadata=None):
        """Create audit log for unauthorized access attempt."""
        return cls.objects.create(
            event_type=RBACPermissionType.UNAUTHORIZED_ATTEMPT,
            status="DENIED",
            user=user,
            user_email=user.email if user else "anonymous",
            user_id_snapshot=user.id if user else None,
            permission=permission,
            resource=resource,
            action=action,
            error_message=error_message,
            metadata=metadata or {},
            risk_level="high"  # Unauthorized attempts are high risk
        )
    
    @classmethod
    def log_approval_required(cls, user, action, approval_request_id, reason="", metadata=None):
        """Create audit log for approval requirement."""
        return cls.objects.create(
            event_type=RBACPermissionType.APPROVAL_REQUIRED,
            status="PENDING_APPROVAL",
            user=user,
            user_email=user.email,
            user_id_snapshot=user.id,
            action=action,
            approval_request_id=approval_request_id,
            reason=reason,
            metadata=metadata or {},
            risk_level="medium"
        )
    
    @classmethod
    def log_approved_action(cls, user, action, approval_request_id, approver_email, metadata=None):
        """Create audit log for approved action execution."""
        return cls.objects.create(
            event_type=RBACPermissionType.APPROVED_ACTION,
            status="SUCCESS",
            user=user,
            user_email=user.email,
            user_id_snapshot=user.id,
            action=action,
            approval_request_id=approval_request_id,
            approver_email=approver_email,
            metadata=metadata or {},
            risk_level="high"
        )
    
    @classmethod
    def log_role_assignment(cls, admin_user, target_user, role_name, reason="", metadata=None):
        """Create audit log for role assignment."""
        return cls.objects.create(
            event_type=RBACPermissionType.ROLE_ASSIGNMENT,
            status="SUCCESS",
            user=admin_user,
            user_email=admin_user.email,
            user_id_snapshot=admin_user.id,
            role_name=role_name,
            target_user_email=target_user.email,
            reason=reason,
            metadata=metadata or {},
            risk_level="high"
        )
    
    @classmethod
    def log_role_revocation(cls, admin_user, target_user, role_name, reason="", metadata=None):
        """Create audit log for role revocation."""
        return cls.objects.create(
            event_type=RBACPermissionType.ROLE_REVOCATION,
            status="SUCCESS",
            user=admin_user,
            user_email=admin_user.email,
            user_id_snapshot=admin_user.id,
            role_name=role_name,
            target_user_email=target_user.email,
            reason=reason,
            metadata=metadata or {},
            risk_level="critical"  # Revoking access is critical
        )
    
    @classmethod
    def log_permission_modification(cls, admin_user, role_name, permission, modification_action, metadata=None):
        """Create audit log for permission modification."""
        return cls.objects.create(
            event_type=RBACPermissionType.PERMISSION_MODIFICATION,
            status="SUCCESS",
            user=admin_user,
            user_email=admin_user.email,
            user_id_snapshot=admin_user.id,
            role_name=role_name,
            permission=permission,
            action=modification_action,  # "add" or "remove"
            metadata=metadata or {},
            risk_level="high"
        )


class RBACApprovalAuditLog(models.Model):
    """
    Audit log specifically for approval workflow operations.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    
    # Approval request details
    approval_request_id = models.UUIDField(db_index=True)
    action = models.CharField(max_length=255, db_index=True)
    workflow_type = models.CharField(max_length=100)
    
    # Requester information
    requested_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="approval_requests_made"
    )
    requested_by_email = models.EmailField()
    request_reason = models.TextField()
    
    # Approval/Rejection details
    event_type = models.CharField(
        max_length=50,
        choices=[
            ("request_created", "Request Created"),
            ("approval_granted", "Approval Granted"),
            ("approval_rejected", "Approval Rejected"),
            ("request_executed", "Request Executed"),
            ("request_expired", "Request Expired"),
        ]
    )
    
    approver = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="approvals_given",
        null=True,
        blank=True
    )
    approver_email = models.EmailField(blank=True)
    approver_comments = models.TextField(blank=True)
    
    # Status and metadata
    status = models.CharField(max_length=20)
    risk_level = models.CharField(max_length=20)
    required_approvals = models.IntegerField(default=1)
    current_approvals = models.IntegerField(default=0)
    
    metadata = models.JSONField(default=dict, blank=True)
    
    class Meta:
        db_table = "rbac_approval_audit_logs"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["-timestamp", "event_type"]),
            models.Index(fields=["approval_request_id"]),
            models.Index(fields=["requested_by", "status"]),
        ]
    
    def __str__(self):
        return f"{self.timestamp} - {self.event_type} - {self.action}"


class RBACDataAccessAuditLog(models.Model):
    """
    Audit log for data access with data scope validation.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    
    # User information
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="data_access_logs"
    )
    user_email = models.EmailField(db_index=True)
    
    # Data access details
    resource_type = models.CharField(max_length=100, db_index=True)  # property, lease, tenant, etc.
    resource_id = models.CharField(max_length=255, db_index=True)
    action = models.CharField(max_length=50)  # view, edit, delete, export
    
    # Data scope validation
    data_scope_type = models.CharField(max_length=100, blank=True)
    data_scope_value = models.CharField(max_length=255, blank=True)
    scope_check_passed = models.BooleanField(default=True)
    
    # Access result
    access_granted = models.BooleanField(default=False)
    denial_reason = models.TextField(blank=True)
    
    # Request details
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    metadata = models.JSONField(default=dict, blank=True)
    
    class Meta:
        db_table = "rbac_data_access_audit_logs"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["-timestamp", "user"]),
            models.Index(fields=["resource_type", "resource_id"]),
            models.Index(fields=["access_granted", "user"]),
        ]
    
    def __str__(self):
        return f"{self.timestamp} - {self.user_email} - {self.action} on {self.resource_type}:{self.resource_id}"


class RBACSecurityAlert(models.Model):
    """
    Security alerts for suspicious RBAC activities.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    
    # Alert details
    alert_type = models.CharField(
        max_length=100,
        choices=[
            ("multiple_unauthorized_attempts", "Multiple Unauthorized Attempts"),
            ("privilege_escalation_attempt", "Privilege Escalation Attempt"),
            ("suspicious_role_change", "Suspicious Role Change"),
            ("unusual_data_access_pattern", "Unusual Data Access Pattern"),
            ("brute_force_permission_check", "Brute Force Permission Check"),
        ],
        db_index=True
    )
    severity = models.CharField(
        max_length=20,
        choices=[
            ("low", "Low"),
            ("medium", "Medium"),
            ("high", "High"),
            ("critical", "Critical"),
        ],
        default="medium",
        db_index=True
    )
    
    # User involved
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="security_alerts",
        null=True,
        blank=True
    )
    user_email = models.EmailField()
    
    # Alert details
    description = models.TextField()
    related_audit_log_ids = models.JSONField(default=list)
    
    # Response
    is_resolved = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="resolved_security_alerts"
    )
    resolution_notes = models.TextField(blank=True)
    
    # Actions taken
    automated_action_taken = models.CharField(max_length=255, blank=True)
    requires_manual_review = models.BooleanField(default=True)
    
    metadata = models.JSONField(default=dict, blank=True)
    
    class Meta:
        db_table = "rbac_security_alerts"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["-timestamp", "severity"]),
            models.Index(fields=["is_resolved", "severity"]),
            models.Index(fields=["user", "-timestamp"]),
        ]
    
    def __str__(self):
        return f"{self.timestamp} - {self.severity.upper()} - {self.alert_type} - {self.user_email}"





