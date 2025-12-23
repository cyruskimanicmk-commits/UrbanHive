"""Canonical ID registry models."""

from __future__ import annotations

import uuid
from django.db import models
from django.utils import timezone


class CanonicalEntityType(models.TextChoices):
    """Supported canonical entity types across Website, REMS, and AFMS."""

    LISTING = "LISTING", "Listing"
    PLOT = "PLOT", "Plot"
    DEAL = "DEAL", "Deal"
    CUSTOMER = "CUSTOMER", "Customer"
    PAYMENT_SCHEDULE = "PAYMENT_SCHEDULE", "Payment Schedule"
    SCHEDULE_LINE = "SCHEDULE_LINE", "Payment Schedule Line"
    RECEIPT = "RECEIPT", "Receipt"
    INVOICE = "INVOICE", "Invoice"
    JOURNAL = "JOURNAL", "Journal"
    STATEMENT_LINE = "STATEMENT_LINE", "Statement Line"
    VENDOR = "VENDOR", "Vendor"
    EMPLOYEE = "EMPLOYEE", "Employee"
    DOCUMENT_PACK = "DOCUMENT_PACK", "Document Pack"


class CanonicalEntity(models.Model):
    """
    Canonical entity registry that locks identifiers to a single source of truth.

    Each record captures correlation metadata so downstream systems can validate
    relationships (e.g., Deal ↔ Plot ↔ Listing).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    entity_type = models.CharField(max_length=50, choices=CanonicalEntityType.choices)
    entity_id = models.UUIDField(help_text="Shared UUID for the entity across modules")
    source_system = models.CharField(
        max_length=50,
        help_text="System that first registered this canonical entity (e.g., WEBSITE, REMS)",
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Arbitrary metadata describing relationships (listing_id, plot_id, deal_id, etc.)",
    )
    checksum = models.CharField(
        max_length=64,
        blank=True,
        help_text="Optional checksum for metadata payload to detect drift",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    retired_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        app_label = "core"
        db_table = "canonical_entities"
        unique_together = (("entity_type", "entity_id"),)
        indexes = [
            models.Index(fields=["entity_type", "entity_id"]),
        ]

    def __str__(self) -> str:  # pragma: no cover - repr helper
        return f"{self.entity_type}:{self.entity_id}"

    def retire(self) -> None:
        """Soft-retire the canonical entity."""
        if not self.retired_at:
            self.retired_at = timezone.now()
            self.save(update_fields=["retired_at"])
