"""Service helpers for the canonical entity registry."""

from __future__ import annotations

from typing import Dict, Optional, Tuple

from django.db import transaction
from django.core.exceptions import ValidationError

from core.models import CanonicalEntity, CanonicalEntityType


class CanonicalRegistryService:
    """Encapsulates canonical entity registry behaviors."""

    @staticmethod
    @transaction.atomic
    def register_entity(
        entity_type: str,
        entity_id,
        source_system: str,
        metadata: Optional[Dict] = None,
    ) -> CanonicalEntity:
        """Create or update a canonical entity entry."""
        metadata = metadata or {}
        entity, _created = CanonicalEntity.objects.update_or_create(
            entity_type=entity_type,
            entity_id=entity_id,
            defaults={
                "source_system": source_system,
                "metadata": metadata,
            },
        )
        return entity

    @staticmethod
    def get_entity(entity_type: str, entity_id) -> CanonicalEntity:
        """Fetch a canonical entity or raise ValidationError."""
        try:
            return CanonicalEntity.objects.get(entity_type=entity_type, entity_id=entity_id)
        except CanonicalEntity.DoesNotExist as exc:  # pragma: no cover - defensive
            raise ValidationError(
                f"Canonical entity {entity_type}:{entity_id} not registered"
            ) from exc

    @staticmethod
    def validate_deal_context(
        deal_id,
        listing_id,
        plot_id,
    ) -> Tuple[bool, str]:
        """
        Ensure deal/listing/plot canonical records exist and relationships match.

        Returns (is_valid, reason)
        """
        try:
            deal = CanonicalRegistryService.get_entity(CanonicalEntityType.DEAL, deal_id)
            listing = CanonicalRegistryService.get_entity(CanonicalEntityType.LISTING, listing_id)
            plot = CanonicalRegistryService.get_entity(CanonicalEntityType.PLOT, plot_id)
        except ValidationError as exc:
            return False, str(exc)

        deal_listing = deal.metadata.get("listing_id")
        deal_plot = deal.metadata.get("plot_id")
        listing_plot = listing.metadata.get("plot_id")

        if deal_listing and str(deal_listing) != str(listing_id):
            return False, "Deal metadata does not match supplied ListingId"

        if deal_plot and str(deal_plot) != str(plot_id):
            return False, "Deal metadata does not match supplied PlotId"

        if listing_plot and str(listing_plot) != str(plot_id):
            return False, "Listing metadata does not match supplied PlotId"

        if str(plot.metadata.get("listing_id", listing_id)) != str(listing_id):
            return False, "Plot metadata does not reference supplied ListingId"

        return True, "Canonical context validated"
