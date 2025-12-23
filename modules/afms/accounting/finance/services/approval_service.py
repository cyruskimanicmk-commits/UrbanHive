"""Approval workflow service."""

from django.db import transaction
from django.core.exceptions import ValidationError

from finance.models import (
    ApprovalWorkflow,
    ApprovalStage,
    WorkflowRule,
)
from finance.models.audit import AuditEvent


class ApprovalService:
    """Service for approval workflow operations."""
    
    @staticmethod
    @transaction.atomic
    def create_approval_workflow(workflow_type, entity_type, entity_id,
                                 entity_description, transaction_amount, user):
        """
        Create a new approval workflow.
        
        Args:
            workflow_type: Type of workflow
            entity_type: Type of entity requiring approval
            entity_id: ID of entity
            entity_description: Description of entity
            transaction_amount: Transaction amount
            user: User requesting approval
        
        Returns:
            ApprovalWorkflow instance
        """
        # Get applicable workflow rule
        workflow_rule = WorkflowRule.get_workflow_for_amount(workflow_type, transaction_amount)
        
        if not workflow_rule:
            raise ValidationError(f"No workflow rule found for {workflow_type} with amount {transaction_amount}")
        
        # Create workflow
        workflow = ApprovalWorkflow.objects.create(
            workflow_type=workflow_type,
            workflow_rule=workflow_rule,
            entity_type=entity_type,
            entity_id=entity_id,
            entity_description=entity_description,
            transaction_amount=transaction_amount,
            requested_by=user,
            created_by=user,
        )
        
        # Create stages
        workflow.create_stages()
        
        return workflow
    
    @staticmethod
    @transaction.atomic
    def approve_stage(stage_id, user, comments=''):
        """
        Approve a workflow stage.
        
        Args:
            stage_id: ApprovalStage ID
            user: User approving
            comments: Approval comments
        
        Returns:
            Updated ApprovalStage
        """
        stage = ApprovalStage.objects.select_related('workflow').get(id=stage_id)
        
        # Check user has permission (would integrate with RBAC)
        # For now, simplified check
        stage.approve(user, comments)
        
        AuditEvent.log_event(
            event_type='APPROVAL_STAGE_APPROVED',
            user=user,
            entity_type='ApprovalStage',
            entity_id=stage.id,
            action='APPROVE',
            new_values={
                'workflow_number': stage.workflow.workflow_number,
                'stage_number': stage.stage_number,
                'comments': comments,
            },
            description=f"Workflow {stage.workflow.workflow_number} stage {stage.stage_number} approved"
        )
        
        return stage
    
    @staticmethod
    @transaction.atomic
    def reject_stage(stage_id, user, comments):
        """
        Reject a workflow stage.
        
        Args:
            stage_id: ApprovalStage ID
            user: User rejecting
            comments: Rejection comments
        
        Returns:
            Updated ApprovalStage
        """
        stage = ApprovalStage.objects.select_related('workflow').get(id=stage_id)
        
        if not comments:
            raise ValidationError("Comments required for rejection")
        
        stage.reject(user, comments)
        
        AuditEvent.log_event(
            event_type='APPROVAL_STAGE_REJECTED',
            user=user,
            entity_type='ApprovalStage',
            entity_id=stage.id,
            action='REJECT',
            new_values={
                'workflow_number': stage.workflow.workflow_number,
                'stage_number': stage.stage_number,
                'comments': comments,
            },
            description=f"Workflow {stage.workflow.workflow_number} stage {stage.stage_number} rejected"
        )
        
        return stage
    
    @staticmethod
    def get_pending_approvals(user, workflow_type=None):
        """
        Get pending approvals for a user.
        
        Args:
            user: User to get approvals for
            workflow_type: Optional workflow type filter
        
        Returns:
            QuerySet of pending ApprovalStages
        """
        # Would filter by user's role in a real implementation
        stages = ApprovalStage.objects.filter(
            status='PENDING'
        ).select_related('workflow')
        
        if workflow_type:
            stages = stages.filter(workflow__workflow_type=workflow_type)
        
        return stages.order_by('-workflow__requested_at')
    
    @staticmethod
    def get_workflow_history(entity_type, entity_id):
        """
        Get approval workflow history for an entity.
        
        Args:
            entity_type: Type of entity
            entity_id: ID of entity
        
        Returns:
            QuerySet of ApprovalWorkflows
        """
        return ApprovalWorkflow.objects.filter(
            entity_type=entity_type,
            entity_id=entity_id
        ).order_by('-requested_at')





