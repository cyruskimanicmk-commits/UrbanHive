"""
Enhanced land asset models with Block and Plot.
Every Plot must inherit legal and planning status from parent Parcel and Project.
"""
import uuid
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator


class Project(models.Model):
    """
    Real estate development project.
    Enhanced with legal and planning status.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    
    # Location
    county = models.CharField(max_length=100)
    sub_county = models.CharField(max_length=100, blank=True)
    ward = models.CharField(max_length=100, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    
    # Legal and planning status
    legal_status = models.CharField(
        max_length=50,
        choices=[
            ("pending", "Pending"),
            ("verified", "Verified"),
            ("approved", "Approved"),
            ("non_compliant", "Non-Compliant"),
        ],
        default="pending"
    )
    planning_status = models.CharField(
        max_length=50,
        choices=[
            ("pending", "Pending"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("under_review", "Under Review"),
        ],
        default="pending"
    )
    zoning_status = models.CharField(
        max_length=50,
        choices=[
            ("compliant", "Compliant"),
            ("non_compliant", "Non-Compliant"),
            ("pending", "Pending"),
        ],
        default="pending"
    )
    county_compliance_status = models.CharField(
        max_length=50,
        choices=[
            ("compliant", "Compliant"),
            ("non_compliant", "Non-Compliant"),
            ("pending", "Pending"),
        ],
        default="pending"
    )
    
    # Subdivision pathway
    subdivision_pathway_confirmed = models.BooleanField(default=False)
    subdivision_pathway_confirmed_at = models.DateTimeField(null=True, blank=True)
    subdivision_pathway_confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="confirmed_subdivision_pathways"
    )
    
    # Due diligence
    due_diligence_complete = models.BooleanField(default=False)
    due_diligence_completed_at = models.DateTimeField(null=True, blank=True)
    due_diligence_completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="project_due_diligence_completed",
        related_query_name="project_due_diligence_completed",
    )
    
    # Marketing launch
    marketing_launch_allowed = models.BooleanField(default=False)
    marketing_launched_at = models.DateTimeField(null=True, blank=True)
    
    # Status
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "projects"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["is_active"]),
            models.Index(fields=["legal_status"]),
            models.Index(fields=["planning_status"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return self.name
    
    def can_launch_marketing(self):
        """Check if marketing launch is allowed."""
        return (
            self.due_diligence_complete and
            self.subdivision_pathway_confirmed and
            self.legal_status == "approved" and
            self.planning_status == "approved"
        )


class Parcel(models.Model):
    """
    Land parcel within a project.
    Each parcel exists once, then links to Blocks and Plots.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="parcels")
    parcel_number = models.CharField(max_length=100)
    title_number = models.CharField(max_length=150, blank=True, db_index=True)
    
    # Size
    acreage = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    size_sqm = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )
    
    # Legal status (inherited from Project, but can be overridden)
    legal_status = models.CharField(
        max_length=50,
        choices=[
            ("pending", "Pending"),
            ("verified", "Verified"),
            ("approved", "Approved"),
            ("non_compliant", "Non-Compliant"),
        ],
        default="pending"
    )
    planning_status = models.CharField(
        max_length=50,
        choices=[
            ("pending", "Pending"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("under_review", "Under Review"),
        ],
        default="pending"
    )
    
    # Tenure
    tenure = models.CharField(
        max_length=20,
        choices=[
            ("freehold", "Freehold"),
            ("leasehold", "Leasehold"),
        ]
    )
    
    # Title and documents
    has_title_deed = models.BooleanField(default=False)
    title_release_allowed = models.BooleanField(default=False)
    title_released_at = models.DateTimeField(null=True, blank=True)
    title_released_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="released_titles"
    )
    
    # Geographic data
    geojson = models.JSONField(null=True, blank=True)
    beaconed = models.BooleanField(default=False)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "parcels"
        unique_together = [["project", "parcel_number"]]
        indexes = [
            models.Index(fields=["project", "parcel_number"]),
            models.Index(fields=["title_number"]),
            models.Index(fields=["legal_status"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.project.name} - Parcel {self.parcel_number}"
    
    def inherit_status_from_project(self):
        """Inherit legal and planning status from parent project."""
        if not self.legal_status or self.legal_status == "pending":
            self.legal_status = self.project.legal_status
        if not self.planning_status or self.planning_status == "pending":
            self.planning_status = self.project.planning_status
        self.save()
    
    def save(self, *args, **kwargs):
        """Auto-inherit status from project if not set."""
        if self.pk is None or not self.legal_status or self.legal_status == "pending":
            self.inherit_status_from_project()
        super().save(*args, **kwargs)


class Block(models.Model):
    """
    Block within a parcel (subdivision unit).
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    parcel = models.ForeignKey(Parcel, on_delete=models.CASCADE, related_name="blocks")
    block_number = models.CharField(max_length=50)
    description = models.TextField(blank=True)
    
    # Size
    acreage = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )
    size_sqm = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )
    
    # Geographic data
    geojson = models.JSONField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "blocks"
        unique_together = [["parcel", "block_number"]]
        indexes = [
            models.Index(fields=["parcel", "block_number"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.parcel} - Block {self.block_number}"
    
    @property
    def project(self):
        """Get parent project."""
        return self.parcel.project
    
    @property
    def legal_status(self):
        """Inherit legal status from parcel."""
        return self.parcel.legal_status
    
    @property
    def planning_status(self):
        """Inherit planning status from parcel."""
        return self.parcel.planning_status


class Plot(models.Model):
    """
    Individual plot - inherits legal and planning status from Parcel and Project.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    parcel = models.ForeignKey(Parcel, on_delete=models.CASCADE, related_name="plots")
    block = models.ForeignKey(
        Block,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="plots"
    )
    plot_number = models.CharField(max_length=50)
    
    # Size
    acreage = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )
    size_sqm = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )
    
    # Legal and planning status (inherited from Parcel/Project)
    legal_status = models.CharField(
        max_length=50,
        choices=[
            ("pending", "Pending"),
            ("verified", "Verified"),
            ("approved", "Approved"),
            ("non_compliant", "Non-Compliant"),
        ],
        default="pending"
    )
    planning_status = models.CharField(
        max_length=50,
        choices=[
            ("pending", "Pending"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("under_review", "Under Review"),
        ],
        default="pending"
    )
    
    # Readiness for sale
    ready_for_sale = models.BooleanField(default=False)
    beacons_installed = models.BooleanField(default=False)
    access_road_ready = models.BooleanField(default=False)
    internal_handover_ready = models.BooleanField(default=False)
    ready_for_sale_checked_at = models.DateTimeField(null=True, blank=True)
    ready_for_sale_checked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="plot_ready_for_sale_checks",
        related_query_name="plot_ready_for_sale_check",
    )
    
    # Listing Readiness Gate - requires verified ownership evidence and internal due diligence
    listing_readiness_gate_passed = models.BooleanField(default=False)
    ownership_evidence_verified = models.BooleanField(default=False)
    ownership_evidence_verified_at = models.DateTimeField(null=True, blank=True)
    ownership_evidence_verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_ownership_evidence",
        related_query_name="verified_ownership"
    )
    internal_due_diligence_complete = models.BooleanField(default=False)
    internal_due_diligence_completed_at = models.DateTimeField(null=True, blank=True)
    internal_due_diligence_completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="completed_internal_due_diligence"
    )
    is_publicly_listed = models.BooleanField(
        default=False,
        help_text="Only true if listing readiness gate passed"
    )
    publicly_listed_at = models.DateTimeField(null=True, blank=True)
    
    # Geographic data
    geojson = models.JSONField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "plots"
        unique_together = [["parcel", "plot_number"]]
        indexes = [
            models.Index(fields=["parcel", "plot_number"]),
            models.Index(fields=["ready_for_sale"]),
            models.Index(fields=["legal_status"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.parcel} - Plot {self.plot_number}"
    
    @property
    def project(self):
        """Get parent project."""
        return self.parcel.project
    
    def inherit_status_from_parents(self):
        """Inherit legal and planning status from parent Parcel and Project."""
        # Inherit from parcel first, then project
        if self.parcel.legal_status and self.parcel.legal_status != "pending":
            self.legal_status = self.parcel.legal_status
        elif self.project.legal_status and self.project.legal_status != "pending":
            self.legal_status = self.project.legal_status
        
        if self.parcel.planning_status and self.parcel.planning_status != "pending":
            self.planning_status = self.parcel.planning_status
        elif self.project.planning_status and self.project.planning_status != "pending":
            self.planning_status = self.project.planning_status
        
        self.save()
    
    def check_ready_for_sale(self, checked_by):
        """Check if plot is ready for sale based on all criteria."""
        if (
            self.beacons_installed and
            self.access_road_ready and
            self.internal_handover_ready and
            self.legal_status == "approved" and
            self.planning_status == "approved"
        ):
            self.ready_for_sale = True
            from django.utils import timezone
            self.ready_for_sale_checked_at = timezone.now()
            self.ready_for_sale_checked_by = checked_by
            self.save()
            return True
        return False
    
    def can_be_publicly_listed(self):
        """
        Listing Readiness Gate: requires verified ownership evidence and internal due diligence.
        """
        return (
            self.ownership_evidence_verified and
            self.internal_due_diligence_complete and
            self.ready_for_sale
        )
    
    def pass_listing_readiness_gate(self, verified_by, completed_by):
        """
        Pass the listing readiness gate after ownership verification and due diligence.
        """
        if not self.can_be_publicly_listed():
            return False, "Ownership evidence and internal due diligence must be complete"
        
        from django.utils import timezone
        self.listing_readiness_gate_passed = True
        self.is_publicly_listed = True
        self.publicly_listed_at = timezone.now()
        self.save()
        return True, "Listing readiness gate passed"
    
    def save(self, *args, **kwargs):
        """Auto-inherit status from parents if not set."""
        if self.pk is None or not self.legal_status or self.legal_status == "pending":
            self.inherit_status_from_parents()
        super().save(*args, **kwargs)

