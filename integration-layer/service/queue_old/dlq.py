"""Persistent DLQ helper for connector failures."""
import logging
from typing import Any, Dict, List
from integration_queue.models import DeadLetterEntry

logger = logging.getLogger(__name__)


def enqueue(topic: str, payload: Dict[str, Any], reason: str = "") -> DeadLetterEntry:
    entry = DeadLetterEntry.objects.create(topic=topic, payload=payload, reason=reason)
    logger.error("DLQ enqueue topic=%s reason=%s", topic, reason)
    return entry


def drain(topic: str | None = None) -> List[DeadLetterEntry]:
    qs = DeadLetterEntry.objects.all()
    if topic:
        qs = qs.filter(topic=topic)
    entries = list(qs)
    DeadLetterEntry.objects.filter(id__in=[e.id for e in entries]).delete()
    return entries
