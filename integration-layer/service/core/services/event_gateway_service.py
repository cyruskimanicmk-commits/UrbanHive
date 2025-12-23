"""
Server-side event gateway ingestion with idempotency + signature verification.
"""
from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any, Dict, Optional

from django.conf import settings
from django.db import IntegrityError, transaction

from core.models import EventGatewayEvent
from core.services.outbox import enqueue_outbox


class EventGatewayService:
    class DuplicateEvent(Exception):
        """Raised when an event with the same dedup_key already exists."""

    class InvalidSignature(Exception):
        """Raised when the provided signature does not match the expected one."""

    def __init__(self) -> None:
        self.shared_secret = getattr(settings, "EVENT_GATEWAY_SHARED_SECRET", "")

    def ingest_event(
        self,
        *,
        name: str,
        source: str,
        listing_id: Optional[str],
        lead_id: Optional[str],
        deal_id: Optional[str],
        location_id: Optional[str],
        session_id: str,
        payload: Dict[str, Any],
        dedup_key: str,
        signature: str,
        raw_body: bytes | None = None,
    ) -> EventGatewayEvent:
        """Persist a gateway event idempotently and emit to outbox for fan-out."""
        if self.shared_secret:
            if not self._verify_signature(signature, raw_body or b""):
                raise self.InvalidSignature()

        try:
            with transaction.atomic():
                event = EventGatewayEvent.objects.create(
                    name=name,
                    source=source,
                    listing_id=listing_id,
                    lead_id=lead_id,
                    deal_id=deal_id,
                    location_id=location_id,
                    session_id=session_id,
                    payload=payload,
                    dedup_key=dedup_key,
                    signature=signature or "",
                )
        except IntegrityError:
            # unique(dedup_key) constraint collision
            raise self.DuplicateEvent()

        # Fan-out via outbox; consumers must be idempotent.
        enqueue_outbox(
            event_type="event_gateway.received",
            aggregate_id=dedup_key,
            payload={
                "name": name,
                "source": source,
                "listing_id": listing_id,
                "lead_id": lead_id,
                "deal_id": deal_id,
                "location_id": location_id,
                "session_id": session_id,
                "payload": payload,
                "dedup_key": dedup_key,
            },
        )
        return event

    def _verify_signature(self, provided: str, body: bytes) -> bool:
        if not provided:
            return False
        expected = hmac.new(self.shared_secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
        try:
            return hmac.compare_digest(provided, expected)
        except Exception:
            return False
