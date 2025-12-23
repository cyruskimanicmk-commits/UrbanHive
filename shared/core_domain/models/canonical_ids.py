"""
Canonical ID Registry - Single Source of Truth for Shared Identifiers.

Enforces: ListingId, PlotId, DealId, CustomerId, ReceiptId, InvoiceId, JournalId
across Website, REMS, and AFMS modules.
"""
import uuid
import hashlib
from datetime import datetime
from typing import Optional, Dict, Any
from django.db import models, transaction
from django.utils import timezone
from django.core.exceptions import ValidationError


class CanonicalEntityType(models.TextChoices):
    """Supported canonical entity types across all modules."""
    
    # Core Inventory
    LISTING = "LISTING", "Listing"
    PLOT = "PLOT", "Plot"
    PARCEL = "PARCEL", "Parcel"
    PROJECT = "PROJECT", "Project"
    
    # Sales Pipeline
    DEAL = "DEAL", "Deal"
    RESERVATION = "RESERVATION", "Reservation"
    
    # Parties
    CUSTOMER = "CUSTOMER", "Customer"
    LEAD = "LEAD", "Lead"
    VENDOR = "VENDOR", "Vendor"
    EMPLOYEE = "EMPLOYEE", "Employee"
    
    # Finance
    RECEIPT = "RECEIPT", "Receipt"
    INVOICE = "INVOICE", "Invoice"
    JOURNAL = "JOURNAL", "Journal"
    PAYMENT_SCHEDULE = "PAYMENT_SCHEDULE", "Payment Schedule"
    SCHEDULE_LINE = "SCHEDULE_LINE", "Schedule Line"
    REFUND = "REFUND", "Refund"
    
    # Marketing
    CAMPAIGN = "CAMPAIGN", "Campaign"
    AD_SET = "AD_SET", "Ad Set"
    AD = "AD", "Ad"
    SOCIAL_JOB = "SOCIAL_JOB", "Social Job"
    LANDING_PAGE_VARIANT = "LANDING_PAGE_VARIANT", "Landing Page Variant"
    
    # Operations
    DOCUMENT_PACK = "DOCUMENT_PACK", "Document Pack"
    EXPORT_JOB = "EXPORT_JOB", "Export Job"
    MESSAGE_CAMPAIGN = "MESSAGE_CAMPAIGN", "Message Campaign"


class SourceSystem(models.TextChoices):
    """Systems that can register canonical entities."""
    
    WEBSITE = "WEBSITE", "Public Website"
    REMS = "REMS", "Real Estate Management System"
    AFMS = "AFMS", "Accounting & Finance Management System"
    INTEGRATION_LAYER = "INTEGRATION_LAYER", "Integration Layer"
    CRM = "CRM", "External CRM"
    PAYMENT_GATEWAY = "PAYMENT_GATEWAY", "Payment Gateway"


class OwnershipBoundary(models.TextChoices):
    """
    Strict ownership boundaries for write operations.
    
    REMS: Submits controlled source events (listings, deals, schedules)
    AFMS: Posts money outcomes (receipts, journals, reconciliations)
    """
    
    REMS_OWNED = "REMS_OWNED", "REMS Owns Write"
    AFMS_OWNED = "AFMS_OWNED", "AFMS Owns Write"
    SHARED_READ = "SHARED_READ", "Read from Either"


# Ownership rules by entity type
ENTITY_OWNERSHIP_MAP = {
    CanonicalEntityType.LISTING: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.PLOT: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.PARCEL: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.PROJECT: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.DEAL: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.RESERVATION: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.CUSTOMER: OwnershipBoundary.SHARED_READ,
    CanonicalEntityType.LEAD: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.VENDOR: OwnershipBoundary.AFMS_OWNED,
    CanonicalEntityType.EMPLOYEE: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.RECEIPT: OwnershipBoundary.AFMS_OWNED,
    CanonicalEntityType.INVOICE: OwnershipBoundary.AFMS_OWNED,
    CanonicalEntityType.JOURNAL: OwnershipBoundary.AFMS_OWNED,
    CanonicalEntityType.PAYMENT_SCHEDULE: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.SCHEDULE_LINE: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.REFUND: OwnershipBoundary.AFMS_OWNED,
    CanonicalEntityType.CAMPAIGN: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.AD_SET: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.AD: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.SOCIAL_JOB: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.LANDING_PAGE_VARIANT: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.DOCUMENT_PACK: OwnershipBoundary.REMS_OWNED,
    CanonicalEntityType.EXPORT_JOB: OwnershipBoundary.SHARED_READ,
    CanonicalEntityType.MESSAGE_CAMPAIGN: OwnershipBoundary.REMS_OWNED,
}


class CanonicalEntityManager(models.Manager):
    """Manager for canonical entity operations."""
    
    def register(
        self,
        entity_type: str,
        entity_id: uuid.UUID,
        source_system: str,
        metadata: Optional[Dict[str, Any]] = None,
        correlation_ids: Optional[Dict[str, uuid.UUID]] = None,
    ) -> "CanonicalEntity":
        """
        Register a new canonical entity with correlation metadata.
        
        Raises ValidationError if entity already exists.
        """
        if self.filter(entity_type=entity_type, entity_id=entity_id).exists():
            raise ValidationError(
                f"Canonical entity {entity_type}:{entity_id} already registered"
            )
        
        full_metadata = metadata or {}
        if correlation_ids:
            full_metadata["correlation_ids"] = {
                k: str(v) for k, v in correlation_ids.items()
            }
        
        return self.create(
            entity_type=entity_type,
            entity_id=entity_id,
            source_system=source_system,
            metadata=full_metadata,
            checksum=self._compute_checksum(full_metadata),
            ownership_boundary=ENTITY_OWNERSHIP_MAP.get(
                entity_type, OwnershipBoundary.SHARED_READ
            ),
        )
    
    def get_or_register(
        self,
        entity_type: str,
        entity_id: uuid.UUID,
        source_system: str,
        **kwargs
    ) -> tuple["CanonicalEntity", bool]:
        """Get existing or register new canonical entity."""
        try:
            entity = self.get(entity_type=entity_type, entity_id=entity_id)
            return entity, False
        except self.model.DoesNotExist:
            entity = self.register(
                entity_type=entity_type,
                entity_id=entity_id,
                source_system=source_system,
                **kwargs
            )
            return entity, True
    
    def lookup_correlations(
        self,
        entity_type: str,
        entity_id: uuid.UUID
    ) -> Dict[str, uuid.UUID]:
        """Look up correlation IDs for an entity."""
        try:
            entity = self.get(entity_type=entity_type, entity_id=entity_id)
            return entity.get_correlation_ids()
        except self.model.DoesNotExist:
            return {}
    
    @staticmethod
    def _compute_checksum(metadata: Dict[str, Any]) -> str:
        """Compute SHA256 checksum of metadata for drift detection."""
        import json
        payload = json.dumps(metadata, sort_keys=True, default=str)
        return hashlib.sha256(payload.encode()).hexdigest()


class CanonicalEntity(models.Model):
    """
    Canonical entity registry that locks identifiers to a single source of truth.
    
    Each record captures correlation metadata so downstream systems can validate
    relationships (e.g., Deal ↔ Plot ↔ Listing ↔ Customer).
    
    Usage:
        # Register a new listing
        entity = CanonicalEntity.objects.register(
            entity_type=CanonicalEntityType.LISTING,
            entity_id=listing.id,
            source_system=SourceSystem.REMS,
            correlation_ids={
                "plot_id": plot.id,
                "project_id": project.id,
            }
        )
        
        # Look up correlations
        correlations = CanonicalEntity.objects.lookup_correlations(
            CanonicalEntityType.DEAL,
            deal_id
        )
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    entity_type = models.CharField(
        max_length=50,
        choices=CanonicalEntityType.choices,
        db_index=True
    )
    entity_id = models.UUIDField(
        db_index=True,
        help_text="Shared UUID for the entity across modules"
    )
    source_system = models.CharField(
        max_length=50,
        choices=SourceSystem.choices,
        help_text="System that first registered this canonical entity"
    )
    ownership_boundary = models.CharField(
        max_length=50,
        choices=OwnershipBoundary.choices,
        default=OwnershipBoundary.SHARED_READ,
        help_text="Which system owns write operations"
    )
    
    # Correlation and metadata
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Correlation IDs and arbitrary metadata"
    )
    checksum = models.CharField(
        max_length=64,
        blank=True,
        help_text="SHA256 checksum of metadata for drift detection"
    )
    
    # Lifecycle
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    retired_at = models.DateTimeField(null=True, blank=True)
    
    objects = CanonicalEntityManager()
    
    class Meta:
        app_label = "shared.core"
        db_table = "canonical_entities"
        unique_together = (("entity_type", "entity_id"),)
        indexes = [
            models.Index(fields=["entity_type", "entity_id"]),
            models.Index(fields=["source_system", "created_at"]),
            models.Index(fields=["ownership_boundary"]),
        ]
        verbose_name = "Canonical Entity"
        verbose_name_plural = "Canonical Entities"
    
    def __str__(self) -> str:
        return f"{self.entity_type}:{self.entity_id}"
    
    def get_correlation_ids(self) -> Dict[str, uuid.UUID]:
        """Extract correlation IDs from metadata."""
        raw = self.metadata.get("correlation_ids", {})
        return {k: uuid.UUID(v) for k, v in raw.items()}
    
    def add_correlation(self, key: str, entity_id: uuid.UUID) -> None:
        """Add a correlation ID to metadata."""
        if "correlation_ids" not in self.metadata:
            self.metadata["correlation_ids"] = {}
        self.metadata["correlation_ids"][key] = str(entity_id)
        self.checksum = CanonicalEntityManager._compute_checksum(self.metadata)
        self.save(update_fields=["metadata", "checksum", "updated_at"])
    
    def retire(self) -> None:
        """Soft-retire the canonical entity."""
        if not self.retired_at:
            self.retired_at = timezone.now()
            self.save(update_fields=["retired_at", "updated_at"])
    
    def is_retired(self) -> bool:
        """Check if entity is retired."""
        return self.retired_at is not None
    
    def validate_ownership(self, requesting_system: str) -> bool:
        """
        Validate that requesting system can write to this entity.
        
        Enforces strict ownership boundary.
        """
        if self.ownership_boundary == OwnershipBoundary.SHARED_READ:
            return True
        
        if self.ownership_boundary == OwnershipBoundary.REMS_OWNED:
            return requesting_system == SourceSystem.REMS
        
        if self.ownership_boundary == OwnershipBoundary.AFMS_OWNED:
            return requesting_system == SourceSystem.AFMS
        
        return False


class CanonicalRelationship(models.Model):
    """
    Explicit relationships between canonical entities for drill-down reliability.
    
    Examples:
        - Deal -> Listing -> Plot -> Parcel -> Project
        - Receipt -> Deal -> Customer
        - LandingPageVariant -> Listing -> Location
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    parent_type = models.CharField(max_length=50, choices=CanonicalEntityType.choices)
    parent_id = models.UUIDField()
    child_type = models.CharField(max_length=50, choices=CanonicalEntityType.choices)
    child_id = models.UUIDField()
    
    relationship_type = models.CharField(
        max_length=50,
        help_text="e.g., 'belongs_to', 'has_many', 'references'"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        app_label = "shared.core"
        db_table = "canonical_relationships"
        unique_together = (("parent_type", "parent_id", "child_type", "child_id"),)
        indexes = [
            models.Index(fields=["parent_type", "parent_id"]),
            models.Index(fields=["child_type", "child_id"]),
        ]
    
    def __str__(self) -> str:
        return f"{self.parent_type}:{self.parent_id} -> {self.child_type}:{self.child_id}"








