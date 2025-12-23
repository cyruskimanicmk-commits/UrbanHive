"""Document management models."""

import hashlib
import os
from django.db import models
from django.core.validators import FileExtensionValidator
from .base import BaseModel
from finance.constants import DocumentType


class Document(BaseModel):
    """Document attachment for financial transactions."""
    
    document_type = models.CharField(
        max_length=50,
        choices=[
            (DocumentType.CONTRACT, 'Contract'),
            (DocumentType.QUOTATION, 'Quotation'),
            (DocumentType.PROFORMA, 'Pro Forma Invoice'),
            (DocumentType.INVOICE, 'Tax Invoice'),
            (DocumentType.RECEIPT, 'Receipt'),
            (DocumentType.BANK_SLIP, 'Bank Slip'),
            (DocumentType.MPESA_STATEMENT, 'M-Pesa Statement'),
            (DocumentType.BANK_STATEMENT, 'Bank Statement'),
            (DocumentType.SEARCH_REPORT, 'Search Report'),
            (DocumentType.TRANSFER_DOCUMENT, 'Transfer Document'),
            (DocumentType.APPROVAL_MEMO, 'Approval Memo'),
            (DocumentType.CUSTOMER_ID, 'Customer ID'),
            (DocumentType.OTHER, 'Other'),
        ],
        db_index=True,
        help_text="Document type"
    )
    
    # File info
    file = models.FileField(
        upload_to='finance/documents/%Y/%m/',
        validators=[
            FileExtensionValidator(
                allowed_extensions=['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx', 'xls', 'xlsx']
            )
        ],
        help_text="Document file"
    )
    file_name = models.CharField(
        max_length=255,
        help_text="Original file name"
    )
    file_size = models.IntegerField(
        help_text="File size in bytes"
    )
    mime_type = models.CharField(
        max_length=100,
        blank=True,
        help_text="MIME type"
    )
    checksum = models.CharField(
        max_length=64,
        db_index=True,
        help_text="SHA-256 checksum for integrity"
    )
    
    # Metadata
    uploaded_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='uploaded_documents',
        help_text="User who uploaded"
    )
    uploaded_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Upload timestamp"
    )
    
    # Entity linking (polymorphic)
    entity_type = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Type of entity (Journal, Invoice, Receipt, etc.)"
    )
    entity_id = models.UUIDField(
        db_index=True,
        help_text="ID of entity"
    )
    
    # Document metadata
    is_mandatory = models.BooleanField(
        default=False,
        help_text="Whether this document is mandatory"
    )
    description = models.TextField(
        blank=True,
        help_text="Document description"
    )
    notes = models.TextField(
        blank=True,
        help_text="Additional notes"
    )
    
    # Verification
    verified = models.BooleanField(
        default=False,
        help_text="Whether document has been verified"
    )
    verified_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='verified_documents',
        null=True,
        blank=True,
        help_text="User who verified"
    )
    verified_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Verification timestamp"
    )
    
    class Meta:
        db_table = 'finance_document'
        verbose_name = 'Document'
        verbose_name_plural = 'Documents'
        ordering = ['-uploaded_at']
        indexes = [
            models.Index(fields=['entity_type', 'entity_id']),
            models.Index(fields=['document_type', 'uploaded_at']),
            models.Index(fields=['checksum']),
        ]
    
    def __str__(self):
        return f"{self.file_name} ({self.get_document_type_display()})"
    
    def save(self, *args, **kwargs):
        """Calculate checksum and extract file metadata."""
        if self.file and not self.checksum:
            # Calculate checksum
            self.file.seek(0)
            file_hash = hashlib.sha256()
            for chunk in self.file.chunks():
                file_hash.update(chunk)
            self.checksum = file_hash.hexdigest()
            self.file.seek(0)
            
            # Extract metadata
            if not self.file_name:
                self.file_name = os.path.basename(self.file.name)
            if not self.file_size:
                self.file_size = self.file.size
        
        super().save(*args, **kwargs)
    
    def verify(self, user):
        """Mark document as verified."""
        from django.utils import timezone
        self.verified = True
        self.verified_by = user
        self.verified_at = timezone.now()
        self.save(update_fields=['verified', 'verified_by', 'verified_at'])
    
    def check_integrity(self):
        """
        Check document integrity against stored checksum.
        
        Returns:
            bool: True if integrity check passes
        """
        if not self.file:
            return False
        
        self.file.seek(0)
        file_hash = hashlib.sha256()
        for chunk in self.file.chunks():
            file_hash.update(chunk)
        current_checksum = file_hash.hexdigest()
        self.file.seek(0)
        
        return current_checksum == self.checksum





