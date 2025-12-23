"""
Consumers for event gateway fan-out to external connectors with health scoring and DLQ.
"""
from __future__ import annotations

import logging
from typing import Dict, Any

from connectors.meta.conversions_api import MetaConversionsAPI
from connectors.google.ads import GoogleAdsConnector
from integration_queue import dlq
from core.models import EventGatewayEvent
from connectors.registry import ConnectorRegistry

logger = logging.getLogger(__name__)


def handle_event_gateway_received(event: Dict[str, Any]) -> None:
    """
    Fan-out normalized events to Meta/Google with retries and health scoring.
    Expects payload with keys: name, source, listing_id, lead_id, deal_id, location_id, session_id, payload, dedup_key.
    """
    payload = event["payload"]["data"] if "data" in event["payload"] else event["payload"]
    dedup_key = payload.get("dedup_key")
    name = payload.get("name")

    # Fetch connector health to decide fan-out behavior
    meta_connector = ConnectorRegistry.get_connector("meta")
    google_connector = ConnectorRegistry.get_connector("google_ads")

    failures = []

    if meta_connector and meta_connector.health_score() > 0.5:
        try:
            api = MetaConversionsAPI()
            api.send_event_payload(payload)
        except Exception as exc:  # pragma: no cover - network
            logger.exception("Meta send failed for dedup_key=%s", dedup_key)
            failures.append(("meta", str(exc)))
            dlq.enqueue("event_gateway.meta", payload, reason=str(exc))

    if google_connector and google_connector.health_score() > 0.5:
        try:
            if payload.get("payload", {}).get("gclid") or payload.get("gclid"):
                google = GoogleAdsConnector()
                google.send_conversion_payload(payload)
        except Exception as exc:  # pragma: no cover - network
            logger.exception("Google send failed for dedup_key=%s", dedup_key)
            failures.append(("google", str(exc)))
            dlq.enqueue("event_gateway.google", payload, reason=str(exc))

    # Mark status on the ingest record if available
    try:
        eg = EventGatewayEvent.objects.get(dedup_key=dedup_key)
        if failures:
            eg.status = "failed"
            eg.dlq_ref = ";".join([f"{f[0]}:{f[1]}" for f in failures])
        else:
            eg.status = "fanned_out"
        eg.save(update_fields=["status", "dlq_ref", "updated_at"])
    except EventGatewayEvent.DoesNotExist:
        pass
