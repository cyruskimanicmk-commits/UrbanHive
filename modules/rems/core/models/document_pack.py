"""
Document Pack models for managing collections of documents.
"""
import uuid
from django.db import models
from django.core.validators import MinValueValidator
from django.conf import settings


class DocumentPack(models.Model):
    """
    Collection of documents for a process or entity.
    Examples: Deal documents, KYC documents, Closure pack.
    """

    class PackType(models.TextChoices):
        DEAL = 'deal', 'Deal Documents'
        KYC = 'kyc', 'KYC Documents'
        CLOSURE = 'closure', 'Project Closure'
        LEGAL = 'legal', 'Legal Documents'
        FINANCE = 'finance', 'Financial Documents'
        COMPLIANCE = 'compliance', 'Compliance Documents'

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        SUBMITTED = 'submitted', 'Submitted'
        UNDER_REVIEW = 'under_review', 'Under Review'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'
        ARCHIVED = 'archived', 'Archived'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Generic foreign key to any entity
    entity_type = models.CharField(max_length=50)  # 'deal', 'project', etc.
    entity_id = models.UUIDField()

    pack_type = models.CharField(max_length=20, choices=PackType.choices)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    required_documents = models.JSONField(default=list, help_text="List of required document types")

    submitted_at = models.DateTimeField(null=True, blank=True)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='submitted_document_packs'
    )

    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_document_packs'
    )

    rejection_reason = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'document_packs'
        indexes = [
            models.Index(fields=['entity_type', 'entity_id']),
            models.Index(fields=['pack_type', 'status']),
        ]
        unique_together = [['entity_type', 'entity_id', 'pack_type']]
        app_label = "core"

    def __str__(self):
        return f"{self.pack_type} - {self.name}"

    def is_complete(self):
        """Check if all required documents are attached."""
        attached_types = set(
            self.items.filter(status='attached').values_list('document_type', flat=True)
        )
        required_types = set(self.required_documents)
        return required_types.issubset(attached_types)

    def can_submit(self):
        """Check if pack can be submitted."""
        return self.status == self.Status.DRAFT and self.is_complete()


class DocumentPackItem(models.Model):
    """
    Individual document within a pack.
    """

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        ATTACHED = 'attached', 'Attached'
        VERIFIED = 'verified', 'Verified'
        REJECTED = 'rejected', 'Rejected'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    document_pack = models.ForeignKey(
        DocumentPack,
        on_delete=models.CASCADE,
        related_name='items'
    )

    document_type = models.CharField(max_length=100)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    is_required = models.BooleanField(default=True)

    # File attachment
    file_path = models.CharField(max_length=500, blank=True)
    file_name = models.CharField(max_length=255, blank=True)
    file_size = models.PositiveIntegerField(null=True, blank=True)
    mime_type = models.CharField(max_length=100, blank=True)

    # Verification
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_documents'
    )
    verification_notes = models.TextField(blank=True)

    rejection_reason = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'document_pack_items'
        indexes = [
            models.Index(fields=['document_pack', 'document_type']),
            models.Index(fields=['status']),
        ]
        unique_together = [['document_pack', 'document_type']]
        app_label = "core"

    def __str__(self):
        return f"{self.document_pack.name} - {self.name}"

    def can_verify(self, user):
        """Check if settings.AUTH_USER_MODEL can verify this document."""
        # Implementation depends on RBAC
        return True  # Placeholder

    def attach_file(self, file_path, file_name, file_size, mime_type):
        """Attach a file to this document item."""
        self.file_path = file_path
        self.file_name = file_name
        self.file_size = file_size
        self.mime_type = mime_type
        self.status = self.Status.ATTACHED
        self.save()
