"""
HTTP-facing entrypoints for the Payment Gateway Hub.

This module is intentionally framework-light; wire into FastAPI/Django DRF as needed.
"""

from __future__ import annotations

from typing import Dict, Any

from integration_layer.service.gateway_hub.registry import GatewayAdapterRegistry
from integration_layer.service.gateway_hub.webhook_handlers import WebhookHandler
from integration_layer.service.gateway_hub.events import emit_event
from integration_layer.service.gateway_hub.contracts import EventEnvelope
from datetime import datetime


def create_payment_intent(payload: Dict[str, Any], secrets: Dict[str, str]) -> Dict[str, Any]:
    provider_code = payload.get("provider_code") or "paystack"
    adapter = GatewayAdapterRegistry.get(provider_code, secrets)
    if not adapter:
        raise ValueError(f"Unsupported provider {provider_code}")
    resp = adapter.create_payment_request(
        amount=payload["amount"],
        currency=payload["currency"],
        customer_reference=payload["customer_reference"],
        schedule_line_ref=payload["schedule_line_id"],
        metadata=payload.get("metadata", {}),
    )
    emit_event(
        EventEnvelope(
            event_type="PaymentAttemptCreated",
            correlation_id=payload.get("correlation_id", payload.get("schedule_line_id", "")),
            idempotency_key=payload.get("idempotency_key", payload.get("schedule_line_id", "")),
            occurred_at=datetime.utcnow(),
            connector_version=adapter.connector_version,
            processor_version="v1",
            payload={"provider_code": provider_code, **resp},
        )
    )
    return resp


def verify_payment_status(provider_code: str, provider_payment_id: str, metadata: Dict[str, Any], secrets: Dict[str, str]) -> Dict[str, Any]:
    adapter = GatewayAdapterRegistry.get(provider_code, secrets)
    if not adapter:
        raise ValueError(f"Unsupported provider {provider_code}")
    return adapter.verify_payment_status(provider_payment_id, metadata)


def receive_webhook(provider_code: str, headers: Dict[str, str], body: bytes, secrets: Dict[str, str]) -> Dict[str, Any]:
    adapter = GatewayAdapterRegistry.get(provider_code, secrets)
    if not adapter:
        raise ValueError(f"Unsupported provider {provider_code}")
    handler = WebhookHandler(adapter)
    return handler.handle(headers=headers, body=body)
