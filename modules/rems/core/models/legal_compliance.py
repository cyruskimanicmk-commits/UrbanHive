"""
Legal, compliance, and due diligence rules.
"""
import uuid
from django.db import models
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey
from django.conf import settings
from .land_assets import Parcel, Project


class DueDiligenceChecklist(models.Model):
    """
    Due diligence checklist for acquisitions.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "due_diligence_checklists"
        app_label = "core"
    
    def __str__(self):
        return self.name


class DueDiligenceChecklistItem(models.Model):
    """
    Individual item in due diligence checklist.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    checklist = models.ForeignKey(
        DueDiligenceChecklist,
        on_delete=models.CASCADE,
        related_name="items"
    )
    item_name = models.CharField(max_length=255)
    item_description = models.TextField(blank=True)
    is_required = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        db_table = "due_diligence_checklist_items"
        ordering = ["order"]
        app_label = "core"
    
    def __str__(self):
        return f"{self.checklist.name} - {self.item_name}"


class DueDiligenceRecord(models.Model):
    """
    Due diligence record for a specific acquisition.
    """
    
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("in_progress", "In Progress"),
        ("complete", "Complete"),
        ("failed", "Failed"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sourcing_case = models.OneToOneField(
        "core.SourcingCase",
        on_delete=models.CASCADE,
        related_name="due_diligence"
    )
    checklist = models.ForeignKey(
        DueDiligenceChecklist,
        on_delete=models.PROTECT,
        related_name="records"
    )
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    completed_at = models.DateTimeField(null=True, blank=True)
    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="completed_due_diligence"
    )
    
    # Results
    title_search_outcome = models.TextField(blank=True)
    encumbrances_found = models.BooleanField(default=False)
    encumbrances_details = models.TextField(blank=True)
    caveats_found = models.BooleanField(default=False)
    caveats_details = models.TextField(blank=True)
    disputes_found = models.BooleanField(default=False)
    disputes_details = models.TextField(blank=True)
    ownership_consistency = models.BooleanField(default=False)
    ownership_notes = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "due_diligence_records"
        app_label = "core"
    
    def __str__(self):
        return f"Due Diligence for {self.sourcing_case}"
    
    def is_complete(self):
        """Check if all required items are complete."""
        required_items = self.checklist.items.filter(is_required=True)
        completed_items = self.items.filter(is_complete=True)
        return required_items.count() == completed_items.count()


class DueDiligenceItemCompletion(models.Model):
    """
    Completion status for individual checklist items.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    due_diligence_record = models.ForeignKey(
        DueDiligenceRecord,
        on_delete=models.CASCADE,
        related_name="items"
    )
    checklist_item = models.ForeignKey(
        DueDiligenceChecklistItem,
        on_delete=models.CASCADE,
        related_name="completions"
    )
    
    is_complete = models.BooleanField(default=False)
    completion_notes = models.TextField(blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="completed_due_diligence_items"
    )
    
    # Document upload
    document_url = models.URLField(blank=True)
    
    class Meta:
        db_table = "due_diligence_item_completions"
        unique_together = [["due_diligence_record", "checklist_item"]]
        app_label = "core"
    
    def __str__(self):
        return f"{self.checklist_item.item_name} - {'Complete' if self.is_complete else 'Pending'}"


class ComplianceRecord(models.Model):
    """
    Compliance record for zoning, land use, and county compliance.
    """
    
    COMPLIANCE_TYPES = [
        ("zoning", "Zoning"),
        ("land_use", "Land Use"),
        ("county", "County Compliance"),
    ]
    
    STATUS_CHOICES = [
        ("compliant", "Compliant"),
        ("non_compliant", "Non-Compliant"),
        ("pending", "Pending"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="compliance_records",
        null=True,
        blank=True
    )
    parcel = models.ForeignKey(
        Parcel,
        on_delete=models.CASCADE,
        related_name="compliance_records",
        null=True,
        blank=True
    )
    
    compliance_type = models.CharField(max_length=50, choices=COMPLIANCE_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    
    # Details
    compliance_details = models.TextField(blank=True)
    non_compliance_reason = models.TextField(blank=True)
    remediation_plan = models.TextField(blank=True)
    
    # Verification
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_compliance"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "compliance_records"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["compliance_type"]),
        ]
        app_label = "core"
    
    def __str__(self):
        target = self.project or self.parcel
        return f"{self.get_compliance_type_display()} - {target} - {self.status}"
    
    def blocks_sale(self):
        """Check if non-compliance blocks sale."""
        return self.status == "non_compliant"


class ContractTemplate(models.Model):
    """
    Approved contract templates with version control.
    """
    
    TEMPLATE_TYPES = [
        ("sale_agreement", "Sale Agreement"),
        ("reservation_agreement", "Reservation Agreement"),
        ("broker_agreement", "Broker Agreement"),
        ("vendor_agreement", "Vendor Agreement"),
    ]
    
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("under_review", "Under Review"),
        ("approved", "Approved"),
        ("archived", "Archived"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    template_type = models.CharField(max_length=50, choices=TEMPLATE_TYPES)
    name = models.CharField(max_length=255)
    version = models.CharField(max_length=20)
    description = models.TextField(blank=True)
    
    # Template content
    template_content = models.TextField()  # Or use a file field
    template_file = models.URLField(blank=True)
    
    # Locked clauses (cannot be modified)
    locked_clauses = models.JSONField(default=list, blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_contract_templates"
    )
    
    # Metadata
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_contract_templates"
    )
    
    class Meta:
        db_table = "contract_templates"
        unique_together = [["template_type", "version"]]
        indexes = [
            models.Index(fields=["template_type", "status"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.name} v{self.version}"


class DocumentCustody(models.Model):
    """
    Document custody with check-in/check-out and dual control.
    """
    
    DOCUMENT_TYPES = [
        ("title_deed", "Title Deed"),
        ("survey_plan", "Survey Plan"),
        ("mutation_plan", "Mutation Plan"),
        ("contract", "Contract"),
        ("other", "Other"),
    ]
    
    STATUS_CHOICES = [
        ("checked_in", "Checked In"),
        ("checked_out", "Checked Out"),
        ("archived", "Archived"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Document details
    document_type = models.CharField(max_length=50, choices=DOCUMENT_TYPES)
    document_name = models.CharField(max_length=255)
    document_url = models.URLField(blank=True)
    document_file = models.FileField(upload_to="documents/", blank=True)
    
    # Generic foreign key to business object
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.UUIDField()
    content_object = GenericForeignKey("content_type", "object_id")
    
    # Custody
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="checked_in")
    checked_out_at = models.DateTimeField(null=True, blank=True)
    checked_out_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="checked_out_documents"
    )
    checked_in_at = models.DateTimeField(null=True, blank=True)
    checked_in_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="checked_in_documents"
    )
    
    # Dual control for sensitive originals
    is_sensitive = models.BooleanField(default=False)
    requires_dual_control = models.BooleanField(default=False)
    dual_control_user_1 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="dual_control_documents_1"
    )
    dual_control_user_2 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="dual_control_documents_2"
    )
    
    # Owner
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_documents"
    )
    
    # Controlled release
    release_allowed = models.BooleanField(default=False)
    released_at = models.DateTimeField(null=True, blank=True)
    released_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="released_documents"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "document_custody"
        indexes = [
            models.Index(fields=["content_type", "object_id"]),
            models.Index(fields=["status"]),
            models.Index(fields=["document_type"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.document_name} - {self.get_status_display()}"
    
    def check_out(self, user):
        """Check out document."""
        if self.status != "checked_in":
            raise ValueError("Document is not checked in")
        
        if self.requires_dual_control and not self.dual_control_user_1 and not self.dual_control_user_2:
            raise ValueError("Dual control required for sensitive documents")
        
        from django.utils import timezone
        
        self.status = "checked_out"
        self.checked_out_at = timezone.now()
        self.checked_out_by = settings.AUTH_USER_MODEL
        self.save()
    
    def check_in(self, user):
        """Check in document."""
        from django.utils import timezone
        
        if self.status != "checked_out":
            raise ValueError("Document is not checked out")
        
        self.status = "checked_in"
        self.checked_in_at = timezone.now()
        self.checked_in_by = settings.AUTH_USER_MODEL
        self.checked_out_by = None
        self.save()


class TitleReleaseChecklist(models.Model):
    """
    Completion checklist for title release.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    parcel = models.OneToOneField(
        Parcel,
        on_delete=models.CASCADE,
        related_name="title_release_checklist"
    )
    
    # Checklist items
    payment_clearance_confirmed = models.BooleanField(default=False)
    statutory_payments_complete = models.BooleanField(default=False)
    registration_complete = models.BooleanField(default=False)
    legal_signoff = models.BooleanField(default=False)
    
    # Legal confirmation
    legal_confirmed_at = models.DateTimeField(null=True, blank=True)
    legal_confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="confirmed_title_releases"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "title_release_checklists"
        app_label = "core"
    
    def __str__(self):
        return f"Title Release Checklist for {self.parcel}"
    
    def is_complete(self):
        """Check if all items are complete."""
        return (
            self.payment_clearance_confirmed and
            self.statutory_payments_complete and
            self.registration_complete and
            self.legal_signoff
        )
    
    def can_release_title(self):
        """Check if title can be released."""
        return self.is_complete() and self.legal_confirmed_by is not None

