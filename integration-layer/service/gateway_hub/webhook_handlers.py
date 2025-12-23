"""Webhook handling and idempotent ingestion into Finance via outbox."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Dict, Any

from integration_layer.service.gateway_hub.contracts import EventEnvelope
from integration_layer.service.gateway_hub.events import emit_event
from integration_layer.service.gateway_hub.adapters.base import PaymentGatewayAdapter


def _hash_bytes(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


class WebhookHandler:
    """Validate, normalize, and emit inbound transaction events."""

    def __init__(self, adapter: PaymentGatewayAdapter) -> None:
        self.adapter = adapter

    def handle(self, headers: Dict[str, str], body: bytes) -> Dict[str, Any]:
        if not self.adapter.validate_webhook(headers, body):
            return {"status": "rejected", "reason": "invalid_signature"}
        normalized = self.adapter.parse_webhook(headers, body)
        idempotency_key = normalized.get("idempotency_key") or normalized.get("provider_tx_id") or _hash_bytes(body)
        payload = {
            **normalized,
            "idempotency_key": idempotency_key,
            "connector_version": self.adapter.connector_version,
            "processor_version": "v1",
        }
        emit_event(
            EventEnvelope(
                event_type="InboundTransactionIngested",
                correlation_id=normalized.get("reference") or normalized.get("provider_tx_id", ""),
                idempotency_key=idempotency_key,
                occurred_at=datetime.utcnow(),
                connector_version=self.adapter.connector_version,
                processor_version="v1",
                payload=payload,
            )
        )
        emit_event(
            EventEnvelope(
                event_type="ProviderWebhookReceived",
                correlation_id=normalized.get("reference") or normalized.get("provider_tx_id", ""),
                idempotency_key=idempotency_key,
                occurred_at=datetime.utcnow(),
                connector_version=self.adapter.connector_version,
                processor_version="v1",
                payload={"provider_code": normalized.get("provider_code"), "raw_payload": normalized.get("raw_payload", {})},
            )
        )
        return {"status": "accepted", "idempotency_key": idempotency_key}
