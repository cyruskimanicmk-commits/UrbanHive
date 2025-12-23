"""Jobs for bulk archiving listings on project closure."""
from django.db import transaction
from core.models import Listing, AuditEvent
from integration_layer.core.services import enqueue_outbox  # adjust if different location


def trigger_bulk_archive(project_id):
    # Placeholder for async enqueue; integrate with Celery/queue in this project.
    bulk_archive_listings({"project_id": project_id})


def bulk_archive_listings(job_payload):
    project_id = job_payload["project_id"]
    qs = Listing.objects.filter(plot__project_id=project_id).exclude(visibility="archived")
    with transaction.atomic():
        for listing in qs.select_for_update():
            listing.visibility = "archived"
            listing.status = "unpublished"
            listing.effective_state = "archived"
            listing.save(update_fields=["visibility", "status", "effective_state"])
            AuditEvent.objects.create(
                actor=None,
                actor_type="system",
                object_type="listing",
                object_id=str(listing.id),
                action="ListingArchived",
                data={"project_id": str(project_id)},
            )
            enqueue_outbox("ListingVisibilityChanged", str(listing.id), {"visibility": "archived"})
    enqueue_outbox("ProjectClosed", str(project_id), {})
