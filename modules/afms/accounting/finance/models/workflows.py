"""Approval workflow models."""

from django.db import models, transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from .base import BaseModel
from finance.constants import ApprovalStatus


class WorkflowRule(BaseModel):
    """Workflow rule configuration."""
    
    workflow_type = models.CharField(
        max_length=50,
        db_index=True,
        help_text="Workflow type (DISCOUNT, WRITEOFF, REFUND, etc.)"
    )
    threshold_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        null=True,
        blank=True,
        help_text="Threshold amount (null = any amount)"
    )
    approval_stages = models.JSONField(
        default=list,
        help_text="List of approval stages with roles and conditions"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this rule is active"
    )
    priority = models.IntegerField(
        default=0,
        help_text="Rule priority (higher = evaluated first)"
    )
    description = models.TextField(
        blank=True,
        help_text="Rule description"
    )
    
    class Meta:
        db_table = 'finance_workflow_rule'
        verbose_name = 'Workflow Rule'
        verbose_name_plural = 'Workflow Rules'
        ordering = ['-priority', 'workflow_type']
    
    def __str__(self):
        return f"{self.workflow_type} - Threshold: {self.threshold_amount or 'Any'}"
    
    @classmethod
    def get_workflow_for_amount(cls, workflow_type, amount):
        """
        Get applicable workflow rule for given type and amount.
        
        Args:
            workflow_type: Type of workflow
            amount: Transaction amount
        
        Returns:
            WorkflowRule or None
        """
        rules = cls.objects.filter(
            workflow_type=workflow_type,
            is_active=True
        ).order_by('-priority', '-threshold_amount')
        
        for rule in rules:
            if rule.threshold_amount is None or amount <= rule.threshold_amount:
                return rule
        
        return None


class ApprovalWorkflow(BaseModel):
    """Approval workflow instance."""
    
    workflow_number = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Workflow number"
    )
    workflow_type = models.CharField(
        max_length=50,
        db_index=True,
        help_text="Workflow type"
    )
    workflow_rule = models.ForeignKey(
        WorkflowRule,
        on_delete=models.PROTECT,
        related_name='workflows',
        null=True,
        blank=True,
        help_text="Workflow rule used"
    )
    
    # Entity being approved
    entity_type = models.CharField(
        max_length=100,
        help_text="Type of entity (CreditNote, Refund, etc.)"
    )
    entity_id = models.UUIDField(
        db_index=True,
        help_text="ID of entity"
    )
    entity_description = models.TextField(
        help_text="Description of entity"
    )
    transaction_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Transaction amount"
    )
    
    # Requestor
    requested_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='approval_workflows_requested',
        help_text="User who requested approval"
    )
    requested_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp of request"
    )
    
    # Status
    current_stage = models.IntegerField(
        default=1,
        help_text="Current approval stage"
    )
    total_stages = models.IntegerField(
        help_text="Total number of approval stages"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            (ApprovalStatus.PENDING, 'Pending'),
            (ApprovalStatus.APPROVED, 'Approved'),
            (ApprovalStatus.REJECTED, 'Rejected'),
            (ApprovalStatus.CANCELLED, 'Cancelled'),
            (ApprovalStatus.EXPIRED, 'Expired'),
        ],
        default=ApprovalStatus.PENDING,
        db_index=True,
        help_text="Workflow status"
    )
    
    # Completion
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of completion"
    )
    
    # Notes
    notes = models.TextField(
        blank=True,
        help_text="Workflow notes"
    )
    
    # Expiration
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Expiration timestamp"
    )
    
    class Meta:
        db_table = 'finance_approval_workflow'
        verbose_name = 'Approval Workflow'
        verbose_name_plural = 'Approval Workflows'
        ordering = ['-requested_at']
        indexes = [
            models.Index(fields=['workflow_type', 'status']),
            models.Index(fields=['entity_type', 'entity_id']),
            models.Index(fields=['status', 'requested_at']),
        ]
    
    def __str__(self):
        return f"{self.workflow_number} - {self.workflow_type} - {self.status}"
    
    def save(self, *args, **kwargs):
        """Generate workflow number if not set."""
        if not self.workflow_number:
            self.workflow_number = self._generate_number()
        super().save(*args, **kwargs)
    
    def _generate_number(self):
        """Generate unique workflow number."""
        from django.db.models import Max
        year = timezone.now().year
        prefix = f"WF-{year}-"
        last = ApprovalWorkflow.objects.filter(
            workflow_number__startswith=prefix
        ).aggregate(max_num=Max('workflow_number'))
        
        if last['max_num']:
            last_num = int(last['max_num'].split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
        
        return f"{prefix}{new_num:05d}"
    
    @transaction.atomic
    def create_stages(self):
        """Create approval stages based on workflow rule."""
        if not self.workflow_rule:
            return
        
        stages_config = self.workflow_rule.approval_stages
        self.total_stages = len(stages_config)
        self.save(update_fields=['total_stages'])
        
        for idx, stage_config in enumerate(stages_config, 1):
            ApprovalStage.objects.create(
                workflow=self,
                stage_number=idx,
                approver_role_name=stage_config.get('role'),
                required_count=stage_config.get('required_count', 1),
                description=stage_config.get('description', ''),
                status=ApprovalStatus.PENDING if idx == 1 else 'WAITING',
            )
    
    @transaction.atomic
    def process_stage_approval(self, stage, approver):
        """
        Process approval of a stage.
        
        Args:
            stage: ApprovalStage that was approved
            approver: User who approved
        """
        # Move to next stage if all current stage approvals complete
        if stage.status == ApprovalStatus.APPROVED:
            next_stage = self.stages.filter(
                stage_number=stage.stage_number + 1
            ).first()
            
            if next_stage:
                next_stage.status = ApprovalStatus.PENDING
                next_stage.save()
                self.current_stage = next_stage.stage_number
                self.save(update_fields=['current_stage'])
            else:
                # All stages complete
                self.status = ApprovalStatus.APPROVED
                self.completed_at = timezone.now()
                self.save(update_fields=['status', 'completed_at'])
    
    @transaction.atomic
    def process_stage_rejection(self, stage, approver):
        """
        Process rejection of a stage.
        
        Args:
            stage: ApprovalStage that was rejected
            approver: User who rejected
        """
        self.status = ApprovalStatus.REJECTED
        self.completed_at = timezone.now()
        self.save(update_fields=['status', 'completed_at'])
    
    def check_expiration(self):
        """Check if workflow has expired."""
        if self.expires_at and timezone.now() > self.expires_at:
            if self.status == ApprovalStatus.PENDING:
                self.status = ApprovalStatus.EXPIRED
                self.completed_at = timezone.now()
                self.save(update_fields=['status', 'completed_at'])
                return True
        return False


class ApprovalStage(BaseModel):
    """Individual approval stage."""
    
    workflow = models.ForeignKey(
        ApprovalWorkflow,
        on_delete=models.CASCADE,
        related_name='stages',
        help_text="Parent workflow"
    )
    stage_number = models.IntegerField(
        help_text="Stage number"
    )
    approver_role_name = models.CharField(
        max_length=100,
        help_text="Role name of approver"
    )
    approver = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='approval_stages',
        null=True,
        blank=True,
        help_text="User who approved this stage"
    )
    required_count = models.IntegerField(
        default=1,
        help_text="Number of approvals required"
    )
    approval_count = models.IntegerField(
        default=0,
        help_text="Number of approvals received"
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ('WAITING', 'Waiting'),
            (ApprovalStatus.PENDING, 'Pending'),
            (ApprovalStatus.APPROVED, 'Approved'),
            (ApprovalStatus.REJECTED, 'Rejected'),
            ('SKIPPED', 'Skipped'),
        ],
        default='WAITING',
        help_text="Stage status"
    )
    
    # Timestamps
    approved_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of approval"
    )
    
    # Comments and documents
    comments = models.TextField(
        blank=True,
        help_text="Approver comments"
    )
    description = models.TextField(
        blank=True,
        help_text="Stage description"
    )
    
    class Meta:
        db_table = 'finance_approval_stage'
        verbose_name = 'Approval Stage'
        verbose_name_plural = 'Approval Stages'
        ordering = ['workflow', 'stage_number']
        unique_together = [['workflow', 'stage_number']]
    
    def __str__(self):
        return f"{self.workflow.workflow_number} - Stage {self.stage_number}"
    
    @transaction.atomic
    def approve(self, approver, comments=''):
        """
        Approve this stage.
        
        Args:
            approver: User approving
            comments: Approval comments
        """
        if self.status != ApprovalStatus.PENDING:
            raise ValidationError("Only pending stages can be approved")
        
        # Check if user has required role
        # (Would need to implement role checking against RBAC system)
        
        self.approver = approver
        self.approval_count += 1
        self.comments = comments
        self.approved_at = timezone.now()
        
        if self.approval_count >= self.required_count:
            self.status = ApprovalStatus.APPROVED
        
        self.save()
        
        # Notify workflow
        if self.status == ApprovalStatus.APPROVED:
            self.workflow.process_stage_approval(self, approver)
    
    @transaction.atomic
    def reject(self, approver, comments):
        """
        Reject this stage.
        
        Args:
            approver: User rejecting
            comments: Rejection comments
        """
        if self.status != ApprovalStatus.PENDING:
            raise ValidationError("Only pending stages can be rejected")
        
        self.approver = approver
        self.status = ApprovalStatus.REJECTED
        self.comments = comments
        self.approved_at = timezone.now()
        self.save()
        
        # Notify workflow
        self.workflow.process_stage_rejection(self, approver)





