"""Integration event processor dispatching outbox messages to consumers."""
import json
import logging
from typing import Callable, Dict

from django.db import transaction

from consumers import CONSUMER_REGISTRY

logger = logging.getLogger(__name__)


def dispatch_outbox_message(message) -> None:
    """
    Dispatch a single OutboxMessage to registered consumer.
    message: OutboxMessage instance with event_type and payload (dict or JSON string).
    """
    payload = message.payload
    if isinstance(payload, str):
        payload = json.loads(payload)

    handler: Callable | None = CONSUMER_REGISTRY.get(message.event_type)
    if not handler:
        logger.warning("No consumer registered for event_type=%s", message.event_type)
        return

    with transaction.atomic():
        handler({"event_type": message.event_type, "payload": payload, "id": str(message.id)})
        # consumers are expected to be idempotent


def process_incoming_event(event_type: str, payload: Dict) -> None:
    """Convenience entrypoint for external events that need dispatch."""
    handler: Callable | None = CONSUMER_REGISTRY.get(event_type)
    if not handler:
        logger.warning("No consumer registered for event_type=%s", event_type)
        return
    handler({"event_type": event_type, "payload": payload, "id": None})
