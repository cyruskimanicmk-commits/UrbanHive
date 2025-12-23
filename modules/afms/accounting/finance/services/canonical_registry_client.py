"""Client utilities for the canonical registry integration."""

import logging
import os
from typing import Dict

import requests
from django.core.exceptions import ValidationError

logger = logging.getLogger(__name__)


class CanonicalRegistryClient:
    """Simple HTTP client for canonical registry operations."""

    BASE_URL = os.getenv(
        "CANONICAL_REGISTRY_BASE_URL",
        "http://localhost:9000/api/v1/canonical",
    )
    TOKEN = os.getenv("CANONICAL_REGISTRY_TOKEN", "")
    ENABLED = os.getenv("CANONICAL_REGISTRY_ENABLED", "false").lower() == "true"

    @classmethod
    def _headers(cls) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if cls.TOKEN:
            headers["Authorization"] = f"Bearer {cls.TOKEN}"
        return headers

    @classmethod
    def _skip_if_disabled(cls):
        if not cls.ENABLED:
            logger.debug("Canonical registry integration disabled; skipping HTTP call")
            return True
        return False

    @classmethod
    def ensure_entity(cls, entity_type: str, entity_id) -> None:
        """Ensure entity exists in registry."""
        if cls._skip_if_disabled():
            return
        url = f"{cls.BASE_URL}/entities/"
        resp = requests.get(
            url,
            params={"entity_type": entity_type, "entity_id": entity_id},
            headers=cls._headers(),
            timeout=5,
        )
        if resp.status_code == 200:
            return
        if resp.status_code == 404:
            raise ValidationError(f"{entity_type} {entity_id} is not registered in canonical registry")
        logger.error("Canonical registry check failed: %s %s", resp.status_code, resp.text)
        raise ValidationError("Failed to validate canonical entity")

    @classmethod
    def register_deal(cls, deal_id, listing_id, plot_id, customer_id) -> None:
        """Register or update Deal entity in canonical registry."""
        if cls._skip_if_disabled():
            return
        payload = {
            "entity_type": "DEAL",
            "entity_id": str(deal_id),
            "source_system": "AFMS",
            "metadata": {
                "listing_id": str(listing_id),
                "plot_id": str(plot_id),
                "customer_id": str(customer_id),
            },
        }
        url = f"{cls.BASE_URL}/entities/"
        resp = requests.post(url, json=payload, headers=cls._headers(), timeout=5)
        if resp.status_code in (200, 201):
            return
        logger.error("Failed to register deal canonical entity: %s %s", resp.status_code, resp.text)
        raise ValidationError("Unable to register deal in canonical registry")

    @classmethod
    def validate_listing_plot(cls, listing_id, plot_id) -> None:
        """Ensure listing and plot exist."""
        cls.ensure_entity("LISTING", listing_id)
        cls.ensure_entity("PLOT", plot_id)

    @classmethod
    def validate_deal_context(cls, deal_id, listing_id, plot_id) -> None:
        """Validate Deal ↔ Listing ↔ Plot relationships."""
        if cls._skip_if_disabled():
            return
        url = f"{cls.BASE_URL}/validate/deal-context/"
        payload = {
            "deal_id": str(deal_id),
            "listing_id": str(listing_id),
            "plot_id": str(plot_id),
        }
        resp = requests.post(url, json=payload, headers=cls._headers(), timeout=5)
        if resp.status_code == 200:
            return
        detail = resp.json().get("detail") if resp.headers.get("Content-Type") == "application/json" else resp.text
        if resp.status_code in (404, 409):
            raise ValidationError(detail or "Canonical registry validation failed")
        logger.error("Canonical deal validation failed: %s %s", resp.status_code, resp.text)
        raise ValidationError("Unable to validate deal context in canonical registry")

    @classmethod
    def ensure_valid_deal_context(cls, deal) -> None:
        """
        Validate a deal instance has canonical identifiers that align in the registry.

        Raises ValidationError if identifiers are missing or mismatched.
        """
        if cls._skip_if_disabled():
            return
        deal_id = getattr(deal, "id", None)
        listing_id = getattr(deal, "listing_id", None)
        plot_id = getattr(deal, "plot_id", None)
        if not (deal_id and listing_id and plot_id):
            raise ValidationError("Deal missing canonical identifiers for listing/plot validation")
        cls.validate_deal_context(deal_id=deal_id, listing_id=listing_id, plot_id=plot_id)
