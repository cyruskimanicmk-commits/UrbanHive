"""
Enhanced RBAC with role-based permissions, data scope, and approval workflows.
"""
import uuid
from django.db import models
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey
from django.conf import settings
# Note: Role and Permission were from integration_layer.core.models.user
# These should be defined locally or imported from the correct location
# For now, using AUTH_USER_MODEL for User references


# Stub Role model for REMS module until integration_layer_core is properly integrated
# This allows ForeignKey references to work without the integration layer being installed
class Role(models.Model):
    """
    Stub Role model for REMS module.
    TODO: Replace with proper integration_layer_core.Role when integration layer is available.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True, db_index=True)
    description = models.TextField(blank=True)
    is_system = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "rems_roles"
        ordering = ["name"]
        app_label = "rems_core"
    
    def __str__(self):
        return self.name


class DataScope(models.Model):
    """
    Data scope for role-based access control (branch, territory, product type).
    """
    
    SCOPE_TYPES = [
        ("branch", "Branch"),
        ("territory", "Territory"),
        ("product_type", "Product Type"),
        ("project", "Project"),
        ("parcel", "Parcel"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    scope_type = models.CharField(max_length=50, choices=SCOPE_TYPES)
    scope_value = models.CharField(max_length=255)  # e.g., "Nairobi Branch", "Project A"
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "data_scopes"
        unique_together = [["scope_type", "scope_value"]]
        indexes = [
            models.Index(fields=["scope_type", "scope_value"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.get_scope_type_display()}: {self.scope_value}"


class RoleDataScope(models.Model):
    """Many-to-many relationship between Role and DataScope."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # Using local Role model stub - TODO: Replace with integration_layer_core.Role when available
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="data_scopes", null=True, blank=True)
    data_scope = models.ForeignKey(DataScope, on_delete=models.CASCADE, related_name="roles")
    
    class Meta:
        db_table = "role_data_scopes"
        unique_together = [["role", "data_scope"]]
        app_label = "core"
    
    def __str__(self):
        role_display = self.role.name if self.role else "Unknown Role"
        return f"{role_display} - {self.data_scope}"


class UserDataScope(models.Model):
    """User-specific data scope assignments."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="data_scopes")
    data_scope = models.ForeignKey(DataScope, on_delete=models.CASCADE, related_name="users")
    assigned_at = models.DateTimeField(auto_now_add=True)
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_data_scopes"
    )
    
    class Meta:
        db_table = "user_data_scopes"
        unique_together = [["user", "data_scope"]]
        app_label = "core"
    
    def __str__(self):
        return f"{self.user} - {self.data_scope}"


class ApprovalWorkflow(models.Model):
    """
    Approval workflow configuration for actions requiring approval.
    """
    
    WORKFLOW_TYPES = [
        ("discount", "Discount"),
        ("price_edit", "Price Edit"),
        ("refund", "Refund"),
        ("title_release", "Title Release"),
        ("contract_template", "Contract Template"),
        ("social_publish", "Social Publishing"),
        ("report_export", "Report Export"),
        ("budget_override", "Budget Override"),
        ("vendor_payment", "Vendor Payment"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workflow_type = models.CharField(max_length=50, choices=WORKFLOW_TYPES, unique=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    
    # Approval steps
    requires_supervisor = models.BooleanField(default=False)
    requires_finance = models.BooleanField(default=False)
    requires_legal = models.BooleanField(default=False)
    requires_two_step = models.BooleanField(default=False)
    
    # Approval roles - using local Role model stub
    # TODO: Replace with integration_layer_core.Role when integration layer is available
    supervisor_role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="supervisor_workflows"
    )
    finance_role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="finance_workflows"
    )
    legal_role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="legal_workflows"
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "approval_workflows"
        indexes = [
            models.Index(fields=["workflow_type"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return self.name


class ApprovalRequest(models.Model):
    """
    Individual approval request following a workflow.
    """
    
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("cancelled", "Cancelled"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workflow = models.ForeignKey(ApprovalWorkflow, on_delete=models.CASCADE, related_name="requests")
    
    # Request details
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="approval_requests")
    request_type = models.CharField(max_length=50)  # e.g., "discount", "price_edit"
    
    # Generic foreign key to the object being approved
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.UUIDField()
    content_object = GenericForeignKey("content_type", "object_id")
    
    # Request data
    request_data = models.JSONField(default=dict)
    reason = models.TextField()
    
    # Approval steps
    supervisor_approved = models.BooleanField(default=False)
    supervisor_approved_at = models.DateTimeField(null=True, blank=True)
    supervisor_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="supervisor_approvals",
        related_query_name="supervisor_approval"
    )
    
    finance_approved = models.BooleanField(default=False)
    finance_approved_at = models.DateTimeField(null=True, blank=True)
    finance_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="finance_approvals",
        related_query_name="finance_approval"
    )
    
    legal_approved = models.BooleanField(default=False)
    legal_approved_at = models.DateTimeField(null=True, blank=True)
    legal_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="legal_approvals",
        related_query_name="legal_approval"
    )
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    approved_at = models.DateTimeField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "approval_requests"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["requested_by"]),
            models.Index(fields=["content_type", "object_id"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.get_request_type_display()} - {self.status}"
    
    def is_fully_approved(self):
        """Check if all required approvals are granted."""
        if not self.workflow:
            return False
        
        if self.workflow.requires_supervisor and not self.supervisor_approved:
            return False
        if self.workflow.requires_finance and not self.finance_approved:
            return False
        if self.workflow.requires_legal and not self.legal_approved:
            return False
        
        return True
    
    def approve_step(self, step_type, approved_by):
        """Approve a specific step."""
        from django.utils import timezone
        
        if step_type == "supervisor":
            self.supervisor_approved = True
            self.supervisor_approved_at = timezone.now()
            self.supervisor_approved_by = approved_by
        elif step_type == "finance":
            self.finance_approved = True
            self.finance_approved_at = timezone.now()
            self.finance_approved_by = approved_by
        elif step_type == "legal":
            self.legal_approved = True
            self.legal_approved_at = timezone.now()
            self.legal_approved_by = approved_by
        
        if self.is_fully_approved():
            self.status = "approved"
            self.approved_at = timezone.now()
        
        self.save()


class DiscountBand(models.Model):
    """
    Discount bands to constrain discount amounts.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    min_discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    max_discount_percent = models.DecimalField(max_digits=5, decimal_places=2)
    requires_approval = models.BooleanField(default=True)
    approval_workflow = models.ForeignKey(
        ApprovalWorkflow,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="discount_bands"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "discount_bands"
        app_label = "core"
    
    def __str__(self):
        return f"{self.name} ({self.min_discount_percent}% - {self.max_discount_percent}%)"
    
    def is_discount_allowed(self, discount_percent):
        """Check if discount is within band."""
        return (
            self.min_discount_percent <= discount_percent <= self.max_discount_percent
        )

