"""
Approval workflow models for social publishing governance.
"""
import uuid
from django.db import models
from django.contrib.postgres.fields import JSONField
from core.models.user import User
from .social_job import SocialJob


class ApprovalWorkflow(models.Model):
    """
    Defines approval workflows and routing rules based on risk scores and content.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True)

    # Risk thresholds
    risk_threshold_low = models.IntegerField(default=0,
                                           help_text="Jobs with score <= this need single approval")
    risk_threshold_medium = models.IntegerField(default=50,
                                              help_text="Jobs with score <= this need dual approval")
    risk_threshold_high = models.IntegerField(default=80,
                                            help_text="Jobs with score > this need Admin approval")

    # Required approvers by risk level
    single_approver_roles = JSONField(default=list,
                                     help_text="List of role names that can single-approve low risk jobs")
    dual_approver_roles = JSONField(default=list,
                                   help_text="List of role names that can dual-approve medium risk jobs")
    admin_approver_roles = JSONField(default=list,
                                    help_text="List of role names that can approve high risk jobs")

    # Special routing rules
    special_routing_rules = JSONField(default=dict,
                                     help_text="Special routing based on content patterns, channels, etc.")

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    def get_required_approvals(self, risk_score):
        """Determine required approvals based on risk score."""
        if risk_score <= self.risk_threshold_low:
            return {'type': 'single', 'roles': self.single_approver_roles}
        elif risk_score <= self.risk_threshold_medium:
            return {'type': 'dual', 'roles': self.dual_approver_roles}
        else:
            return {'type': 'admin', 'roles': self.admin_approver_roles}


class ApprovalRequest(models.Model):
    """
    Individual approval requests within a workflow.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    social_job = models.ForeignKey(SocialJob, on_delete=models.CASCADE,
                                  related_name='approval_requests')
    workflow = models.ForeignKey(ApprovalWorkflow, on_delete=models.CASCADE)

    APPROVAL_TYPE_CHOICES = [
        ('brand_review', 'Brand Review'),
        ('compliance_review', 'Compliance Review'),
        ('final_approval', 'Final Approval'),
        ('dual_control', 'Dual Control'),
        ('admin_override', 'Admin Override'),
    ]
    approval_type = models.CharField(max_length=20, choices=APPROVAL_TYPE_CHOICES)

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('escalated', 'Escalated'),
        ('expired', 'Expired'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Required approvers
    required_approvers = JSONField(default=list,
                                  help_text="List of user IDs or role names required to approve")
    current_approvers = JSONField(default=list,
                                 help_text="List of users who have already approved")

    # Approval details
    approval_notes = JSONField(default=dict,
                              help_text="Notes and comments from approvers")
    rejection_reason = models.TextField(blank=True)

    # Timing
    requested_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    # Escalation
    escalated_to = models.ForeignKey(User, null=True, blank=True,
                                    on_delete=models.SET_NULL,
                                    related_name='escalated_approvals')
    escalation_reason = models.TextField(blank=True)

    class Meta:
        ordering = ['-requested_at']
        indexes = [
            models.Index(fields=['social_job', 'status']),
            models.Index(fields=['status', 'expires_at']),
        ]

    def __str__(self):
        return f"{self.approval_type} for job {self.social_job.id}"

    def can_approve(self, user):
        """Check if user can approve this request."""
        # Check if user is in required approvers list
        if str(user.id) in self.required_approvers:
            return True

        # Check if user has required roles (would need role checking logic)
        # This would integrate with the RBAC system
        return False

    def add_approval(self, user, notes=None):
        """Add an approval from a user."""
        if str(user.id) not in self.current_approvers:
            self.current_approvers.append(str(user.id))
            if notes:
                self.approval_notes[str(user.id)] = notes

            # Check if all required approvals are met
            if set(self.current_approvers) >= set(self.required_approvers):
                self.status = 'approved'
                self.completed_at = timezone.now()
            else:
                # For dual control, we might need additional logic
                pass

            self.save()

    def reject(self, user, reason):
        """Reject the approval request."""
        self.status = 'rejected'
        self.rejection_reason = reason
        self.completed_at = timezone.now()
        self.save()


class ApprovalPolicy(models.Model):
    """
    Dynamic policies that can override workflow rules.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True)

    # Policy conditions (JSON-based rules)
    conditions = JSONField(default=dict,
                          help_text="Conditions that trigger this policy")

    # Policy actions
    actions = JSONField(default=dict,
                       help_text="Actions to take when conditions are met")

    # Policy metadata
    priority = models.IntegerField(default=0, help_text="Higher priority policies override lower ones")
    is_active = models.BooleanField(default=True)

    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Audit
    activation_count = models.IntegerField(default=0)
    last_activated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-priority', '-created_at']

    def __str__(self):
        return self.name

    def evaluate(self, social_job, context=None):
        """
        Evaluate if this policy applies to a social job.
        Returns actions to take if policy matches.
        """
        # This would implement policy evaluation logic
        # For now, return empty dict
        return {}

    def activate(self):
        """Record policy activation."""
        self.activation_count += 1
        self.last_activated_at = timezone.now()
        self.save()
