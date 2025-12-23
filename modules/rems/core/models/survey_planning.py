"""
Survey, planning, and subdivision delivery rules.
"""
import uuid
from django.db import models
from django.conf import settings
from .land_assets import Project, Parcel, Block, Plot


class ProjectPlanning(models.Model):
    """
    Project planning details including plot sizes, access roads, beacons, utilities.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.OneToOneField(
        Project,
        on_delete=models.CASCADE,
        related_name="planning"
    )
    
    # Planned plot sizes
    planned_plot_sizes = models.JSONField(default=list, blank=True)  # List of plot size configurations
    total_planned_plots = models.PositiveIntegerField(default=0)
    
    # Access roads
    access_road_planned = models.BooleanField(default=False)
    access_road_status = models.CharField(
        max_length=50,
        choices=[
            ("not_started", "Not Started"),
            ("in_progress", "In Progress"),
            ("complete", "Complete"),
        ],
        default="not_started"
    )
    access_road_notes = models.TextField(blank=True)
    
    # Beacon status
    beacon_status = models.CharField(
        max_length=50,
        choices=[
            ("not_installed", "Not Installed"),
            ("partial", "Partial"),
            ("complete", "Complete"),
        ],
        default="not_installed"
    )
    beacon_installation_date = models.DateField(null=True, blank=True)
    
    # Utility coordination
    utility_coordination_tasks = models.JSONField(default=list, blank=True)  # List of utility tasks
    utility_coordination_status = models.CharField(
        max_length=50,
        choices=[
            ("not_started", "Not Started"),
            ("in_progress", "In Progress"),
            ("complete", "Complete"),
        ],
        default="not_started"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "project_planning"
        app_label = "core"
    
    def __str__(self):
        return f"Planning for {self.project.name}"


class SurveyInstruction(models.Model):
    """
    Survey instructions with versions and approval status.
    """
    
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="survey_instructions"
    )
    instruction_number = models.CharField(max_length=50, unique=True, db_index=True)
    version = models.CharField(max_length=20)
    
    # Instruction details
    instruction_content = models.TextField()
    instruction_document = models.URLField(blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_survey_instructions"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_survey_instructions"
    )
    
    class Meta:
        db_table = "survey_instructions"
        unique_together = [["project", "version"]]
        indexes = [
            models.Index(fields=["instruction_number"]),
            models.Index(fields=["status"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Survey Instruction {self.instruction_number} v{self.version}"


class MutationPlan(models.Model):
    """
    Mutation plan with versions and approval status.
    """
    
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="mutation_plans"
    )
    plan_number = models.CharField(max_length=50, unique=True, db_index=True)
    version = models.CharField(max_length=20)
    
    # Plan details
    plan_content = models.TextField(blank=True)
    plan_document = models.URLField(blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_mutation_plans"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_mutation_plans"
    )
    
    class Meta:
        db_table = "mutation_plans"
        unique_together = [["project", "version"]]
        indexes = [
            models.Index(fields=["plan_number"]),
            models.Index(fields=["status"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Mutation Plan {self.plan_number} v{self.version}"


class SubdivisionPlan(models.Model):
    """
    Subdivision plan with versions and approval status.
    """
    
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="subdivision_plans"
    )
    plan_number = models.CharField(max_length=50, unique=True, db_index=True)
    version = models.CharField(max_length=20)
    
    # Plan details
    plan_content = models.TextField(blank=True)
    plan_document = models.URLField(blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_subdivision_plans"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_subdivision_plans"
    )
    
    class Meta:
        db_table = "subdivision_plans"
        unique_together = [["project", "version"]]
        indexes = [
            models.Index(fields=["plan_number"]),
            models.Index(fields=["status"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Subdivision Plan {self.plan_number} v{self.version}"


class PlotReadinessCheck(models.Model):
    """
    Plot readiness check for sale.
    A Plot cannot be marked Ready For Sale until all checks pass.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plot = models.OneToOneField(
        Plot,
        on_delete=models.CASCADE,
        related_name="readiness_check"
    )
    
    # Readiness criteria
    beacons_installed = models.BooleanField(default=False)
    beacons_verified_at = models.DateTimeField(null=True, blank=True)
    beacons_verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_beacons"
    )
    
    access_road_ready = models.BooleanField(default=False)
    access_road_verified_at = models.DateTimeField(null=True, blank=True)
    access_road_verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_access_roads"
    )
    
    internal_handover_ready = models.BooleanField(default=False)
    internal_handover_verified_at = models.DateTimeField(null=True, blank=True)
    internal_handover_verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_internal_handovers"
    )
    
    # Overall readiness
    ready_for_sale = models.BooleanField(default=False)
    ready_for_sale_checked_at = models.DateTimeField(null=True, blank=True)
    ready_for_sale_checked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="plot_readiness_checks",
        related_query_name="plot_readiness_check",
    )
    
    # Notes
    notes = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "plot_readiness_checks"
        app_label = "core"
    
    def __str__(self):
        return f"Readiness Check for {self.plot}"
    
    def check_readiness(self, checked_by):
        """Check if plot is ready for sale based on all criteria."""
        if (
            self.beacons_installed and
            self.access_road_ready and
            self.internal_handover_ready and
            self.plot.legal_status == "approved" and
            self.plot.planning_status == "approved"
        ):
            self.ready_for_sale = True
            from django.utils import timezone
            self.ready_for_sale_checked_at = timezone.now()
            self.ready_for_sale_checked_by = checked_by
            self.plot.ready_for_sale = True
            self.plot.save()
            self.save()
            return True
        return False


class PlotGeometryChange(models.Model):
    """
    Track changes to plot geometry or numbering.
    Triggers controlled reissue workflow.
    """
    
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("completed", "Completed"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plot = models.ForeignKey(
        Plot,
        on_delete=models.CASCADE,
        related_name="geometry_changes"
    )
    
    # Change details
    change_type = models.CharField(
        max_length=50,
        choices=[
            ("geometry", "Geometry Change"),
            ("numbering", "Numbering Change"),
            ("both", "Both"),
        ]
    )
    change_reason = models.TextField()
    old_geometry = models.JSONField(null=True, blank=True)
    new_geometry = models.JSONField(null=True, blank=True)
    old_plot_number = models.CharField(max_length=50, blank=True)
    new_plot_number = models.CharField(max_length=50, blank=True)
    
    # Workflow
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_plot_changes"
    )
    
    # Reissue tracking
    reissue_triggered = models.BooleanField(default=False)
    reissue_completed = models.BooleanField(default=False)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_plot_changes"
    )
    
    class Meta:
        db_table = "plot_geometry_changes"
        indexes = [
            models.Index(fields=["status"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Geometry Change for {self.plot} - {self.status}"
    
    def trigger_reissue_workflow(self):
        """Trigger controlled reissue workflow."""
        # This would update all dependent records
        # Implementation depends on your reissue workflow
        self.reissue_triggered = True
        self.save()

