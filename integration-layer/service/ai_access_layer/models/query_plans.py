from django.db import models
from django.contrib.auth import get_user_model
from django.contrib.postgres.fields import JSONField
from django.utils import timezone
import uuid

User = get_user_model()


class QueryPlan(models.Model):
    """
    Structured execution plans for AI queries.
    Constrains and validates tool calls before execution.
    """

    PLAN_STATUS = [
        ('draft', 'Draft'),
        ('validated', 'Validated'),
        ('executing', 'Executing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('rejected', 'Rejected'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Context
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='query_plans')
    session_id = models.UUIDField(db_index=True)
    original_query = models.TextField()  # Original natural language query

    # Plan structure
    plan_steps = JSONField(default=list)  # Array of tool call definitions
    estimated_complexity = models.PositiveIntegerField(default=1)  # 1-10 scale

    # Validation and policy
    rbac_validation = JSONField(default=dict)  # RBAC checks performed
    scope_filters = JSONField(default=dict)  # Applied row-level filters
    field_masking_rules = JSONField(default=dict)  # Fields to mask and why

    # Execution tracking
    status = models.CharField(max_length=20, choices=PLAN_STATUS, default='draft')
    created_at = models.DateTimeField(default=timezone.now)
    validated_at = models.DateTimeField(null=True, blank=True)
    executed_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    # Results and errors
    execution_results = JSONField(default=dict)  # Results from each step
    errors_encountered = JSONField(default=list)  # Errors during execution
    policy_violations = JSONField(default=list)  # Policy violations detected

    # Performance
    total_execution_time_ms = models.PositiveIntegerField(null=True)
    tools_executed_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status', '-created_at']),
            models.Index(fields=['session_id']),
            models.Index(fields=['status', '-created_at']),
        ]

    def __str__(self):
        return f"Query Plan {self.id} by {self.user} ({self.status})"

    def validate_plan(self, rbac_checks, scope_filters, masking_rules):
        """Mark plan as validated with security context"""
        self.rbac_validation = rbac_checks
        self.scope_filters = scope_filters
        self.field_masking_rules = masking_rules
        self.status = 'validated'
        self.validated_at = timezone.now()
        self.save(update_fields=[
            'rbac_validation', 'scope_filters', 'field_masking_rules',
            'status', 'validated_at'
        ])

    def start_execution(self):
        """Mark plan as executing"""
        self.status = 'executing'
        self.executed_at = timezone.now()
        self.save(update_fields=['status', 'executed_at'])

    def complete_execution(self, results, execution_time_ms, tools_count):
        """Mark plan as completed with results"""
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.execution_results = results
        self.total_execution_time_ms = execution_time_ms
        self.tools_executed_count = tools_count
        self.save(update_fields=[
            'status', 'completed_at', 'execution_results',
            'total_execution_time_ms', 'tools_executed_count'
        ])

    def fail_execution(self, errors):
        """Mark plan as failed with errors"""
        self.status = 'failed'
        self.errors_encountered = errors
        self.completed_at = timezone.now()
        self.save(update_fields=['status', 'errors_encountered', 'completed_at'])

    def reject_plan(self, violations):
        """Reject plan due to policy violations"""
        self.status = 'rejected'
        self.policy_violations = violations
        self.completed_at = timezone.now()
        self.save(update_fields=['status', 'policy_violations', 'completed_at'])


class PlanStep(models.Model):
    """
    Individual steps within a query plan.
    Each step represents a tool call with parameters.
    """

    STEP_TYPES = [
        ('tool_call', 'Tool Call'),
        ('validation', 'Validation Check'),
        ('transformation', 'Data Transformation'),
        ('aggregation', 'Result Aggregation'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    query_plan = models.ForeignKey(QueryPlan, on_delete=models.CASCADE, related_name='steps')

    step_number = models.PositiveIntegerField()
    step_type = models.CharField(max_length=20, choices=STEP_TYPES, default='tool_call')

    # Step definition
    tool_name = models.CharField(max_length=50, blank=True)
    parameters = JSONField(default=dict)
    expected_output = JSONField(default=dict)  # Expected result structure

    # Dependencies
    depends_on_steps = JSONField(default=list)  # List of step numbers this depends on

    # Execution
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    execution_time_ms = models.PositiveIntegerField(null=True)

    # Results
    result_data = JSONField(default=dict)
    result_metadata = JSONField(default=dict)  # Field counts, links, etc.

    # Error handling
    error_message = models.TextField(blank=True)
    retry_count = models.PositiveIntegerField(default=0)
    max_retries = models.PositiveIntegerField(default=3)

    class Meta:
        ordering = ['query_plan', 'step_number']
        indexes = [
            models.Index(fields=['query_plan', 'step_number']),
            models.Index(fields=['tool_name']),
        ]
        unique_together = [['query_plan', 'step_number']]

    def __str__(self):
        return f"Step {self.step_number} ({self.tool_name}) in plan {self.query_plan.id}"

    def execute_step(self):
        """Mark step as started"""
        self.started_at = timezone.now()
        self.save(update_fields=['started_at'])

    def complete_step(self, result_data, metadata=None):
        """Mark step as completed with results"""
        self.completed_at = timezone.now()
        if self.started_at:
            self.execution_time_ms = int((self.completed_at - self.started_at).total_seconds() * 1000)

        self.result_data = result_data
        if metadata:
            self.result_metadata = metadata

        self.save(update_fields=[
            'completed_at', 'execution_time_ms', 'result_data', 'result_metadata'
        ])

    def fail_step(self, error_message):
        """Mark step as failed"""
        self.error_message = error_message
        self.retry_count += 1
        self.completed_at = timezone.now()

        if self.started_at and not self.execution_time_ms:
            self.execution_time_ms = int((self.completed_at - self.started_at).total_seconds() * 1000)

        self.save(update_fields=[
            'error_message', 'retry_count', 'completed_at', 'execution_time_ms'
        ])

    def should_retry(self):
        """Check if step should be retried"""
        return self.retry_count < self.max_retries and self.error_message


class QueryTemplate(models.Model):
    """
    Reusable query templates for common AI patterns.
    """

    TEMPLATE_TYPES = [
        ('read_only', 'Read Only Query'),
        ('task_coach', 'Task Coaching'),
        ('analytics', 'Analytics Query'),
        ('write_proposal', 'Write Proposal'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    name = models.CharField(max_length=100, unique=True)
    display_name = models.CharField(max_length=200)
    description = models.TextField()

    template_type = models.CharField(max_length=20, choices=TEMPLATE_TYPES)
    template_plan = JSONField(default=dict)  # Template structure with placeholders

    # Usage constraints
    required_permissions = JSONField(default=list)  # Required permissions
    allowed_roles = JSONField(default=list)  # Roles that can use this template

    # Metadata
    created_by = models.CharField(max_length=100)
    created_at = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)

    tags = JSONField(default=list)  # Categorization tags

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"Template: {self.name}"

    def instantiate_plan(self, parameters):
        """Create a query plan from this template with given parameters"""
        # This would contain logic to fill in template placeholders
        # For now, return the template structure
        return self.template_plan
