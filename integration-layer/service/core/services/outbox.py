"""Outbox enqueue helper wired to dispatcher."""
import uuid
from datetime import datetime
from typing import Callable, Dict, Any

from django.utils import timezone

from core.models import OutboxMessage


def enqueue_outbox(
    event_type: str,
    aggregate_id: str,
    payload: dict,
    dispatch_fn: Callable[[str, Dict[str, Any]], None] | None = None,
):
    """
    Create an outbox message with idempotency friendly aggregate_id embedded.
    If a dispatcher is provided, push immediately; otherwise celery will pick it up.
    """
    enriched_payload = {
        "aggregate_id": aggregate_id,
        "data": payload,
        "idempotency_key": str(uuid.uuid4()),
        "emitted_at": datetime.utcnow().isoformat(),
    }
    message = OutboxMessage.objects.create(
        event_type=event_type,
        payload=enriched_payload,
        status="pending",
    )

    if dispatch_fn:
        dispatch_fn(event_type, enriched_payload)
        message.status = "processed"
        message.processed_at = timezone.now()
        message.save(update_fields=["status", "processed_at"])
