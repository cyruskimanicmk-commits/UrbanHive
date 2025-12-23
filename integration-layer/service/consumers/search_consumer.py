"""Search index consumer for ListingVisibilityChanged events."""
import logging

from core.services.outbox import enqueue_outbox

logger = logging.getLogger(__name__)


class SearchIndexClient:
    """Very small wrapper around search index actions (replace with real client)."""

    def delete(self, listing_id: str):
        logger.info("Removing listing %s from public index", listing_id)
        # Integrate with actual search backend here

    def upsert(self, listing_id: str, document: dict):
        logger.info("Upserting listing %s into public index", listing_id)
        # Integrate with actual search backend here
        # Example: client.index(index=\"listings_public\", id=listing_id, document=document)


def build_public_doc(listing_id: str, visibility: str) -> dict:
    """Transform internal listing data to public index document."""
    # Minimal placeholder payload; expand with real fields when available.
    return {"id": listing_id, "visibility": visibility}


def handle_listing_visibility_changed(event):
    """
    Idempotent handler for listing visibility changes.
    When visibility = archived -> remove from public index.
    When visibility = public -> upsert into public index.
    When visibility = internal -> remove from public index.
    """
    listing_id = event["payload"]["aggregate_id"]
    visibility = event["payload"]["data"].get("visibility")

    search_client = SearchIndexClient()

    if visibility == "archived":
        search_client.delete(listing_id)
    elif visibility == "public":
        search_client.upsert(listing_id, build_public_doc(listing_id, visibility))
    else:
        # internal -> ensure removed from public index
        search_client.delete(listing_id)

    enqueue_outbox("SearchIndexHandled", listing_id, {"visibility": visibility})
