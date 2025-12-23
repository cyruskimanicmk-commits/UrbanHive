"""Base model classes for Finance subsystem."""

import uuid
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


class BaseModel(models.Model):
    """Abstract base model with common fields."""
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique identifier"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when record was created"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Timestamp when record was last updated"
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='%(class)s_created',
        null=True,
        blank=True,
        help_text="User who created this record"
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='%(class)s_updated',
        null=True,
        blank=True,
        help_text="User who last updated this record"
    )
    
    class Meta:
        abstract = True
        ordering = ['-created_at']
    
    def __str__(self):
        return str(self.id)


class ImmutableModel(BaseModel):
    """Abstract model for immutable records (journals, audit logs)."""
    
    class Meta:
        abstract = True
    
    def save(self, *args, **kwargs):
        """Override save to prevent updates after creation."""
        if self.pk and not kwargs.pop('force_update', False):
            raise ValueError(
                f"{self.__class__.__name__} is immutable. "
                "Use reversals or adjusting entries instead."
            )
        super().save(*args, **kwargs)
    
    def delete(self, *args, **kwargs):
        """Prevent deletion of immutable records."""
        raise ValueError(
            f"{self.__class__.__name__} cannot be deleted. "
            "Use status changes or reversals instead."
        )


class SyncableModel(BaseModel):
    """Abstract model for offline-sync capable records."""
    
    last_synced_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of last successful sync"
    )
    sync_status = models.CharField(
        max_length=20,
        choices=[
            ('PENDING', 'Pending Sync'),
            ('SYNCED', 'Synced'),
            ('CONFLICT', 'Conflict'),
            ('ERROR', 'Error'),
        ],
        default='PENDING',
        help_text="Sync status for offline-first architecture"
    )
    sync_version = models.IntegerField(
        default=1,
        help_text="Version number for optimistic locking"
    )
    idempotency_key = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True,
        db_index=True,
        help_text="Unique key for idempotent operations"
    )
    
    class Meta:
        abstract = True
    
    def mark_synced(self):
        """Mark record as successfully synced."""
        self.sync_status = 'SYNCED'
        self.last_synced_at = timezone.now()
        self.save(update_fields=['sync_status', 'last_synced_at'])
    
    def increment_version(self):
        """Increment sync version for optimistic locking."""
        self.sync_version += 1
        self.save(update_fields=['sync_version'])


class ApprovalRequiredMixin(models.Model):
    """Mixin for models requiring approval workflows."""
    
    approval_status = models.CharField(
        max_length=20,
        choices=[
            ('DRAFT', 'Draft'),
            ('PENDING', 'Pending Approval'),
            ('APPROVED', 'Approved'),
            ('REJECTED', 'Rejected'),
            ('CANCELLED', 'Cancelled'),
        ],
        default='DRAFT',
        help_text="Approval status"
    )
    approved_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='%(class)s_approved',
        null=True,
        blank=True,
        help_text="User who approved"
    )
    approved_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of approval"
    )
    approval_notes = models.TextField(
        blank=True,
        help_text="Notes from approver"
    )
    
    class Meta:
        abstract = True
    
    def approve(self, user, notes=''):
        """Approve this record."""
        if self.approval_status != 'PENDING':
            raise ValueError("Only pending records can be approved")
        
        self.approval_status = 'APPROVED'
        self.approved_by = user
        self.approved_at = timezone.now()
        self.approval_notes = notes
        self.save(update_fields=[
            'approval_status', 'approved_by', 'approved_at', 'approval_notes'
        ])
    
    def reject(self, user, notes):
        """Reject this record."""
        if self.approval_status != 'PENDING':
            raise ValueError("Only pending records can be rejected")
        
        self.approval_status = 'REJECTED'
        self.approved_by = user
        self.approved_at = timezone.now()
        self.approval_notes = notes
        self.save(update_fields=[
            'approval_status', 'approved_by', 'approved_at', 'approval_notes'
        ])


class DocumentAttachmentMixin(models.Model):
    """Mixin for models that require document attachments."""
    
    # This will be a ManyToMany relationship to Document model
    # Defined in each concrete model as: documents = models.ManyToManyField('Document')
    
    class Meta:
        abstract = True
    
    def has_required_documents(self):
        """Check if all required documents are attached."""
        required_doc_types = self.get_required_document_types()
        attached_doc_types = set(
            self.documents.values_list('document_type', flat=True)
        )
        return required_doc_types.issubset(attached_doc_types)
    
    def get_required_document_types(self):
        """Override in subclasses to specify required document types."""
        return set()





