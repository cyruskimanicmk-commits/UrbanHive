"""Compatibility shim to reuse integration_layer event processor."""
from integration_layer.core.services.event_processor import (  # noqa: F401
    dispatch_outbox_message,
    process_incoming_event,
)

__all__ = ["dispatch_outbox_message", "process_incoming_event"]
