"""Finance integration event consumers (webhook/outbox dispatch)."""

import logging
import os
import requests

from core.services.webhook_service import WebhookService

logger = logging.getLogger(__name__)


def _finance_base() -> str:
    return os.environ.get("FINANCE_API_BASE", "http://localhost:8000/finance/v1")


def _finance_token() -> str:
    return os.environ.get("FINANCE_SERVICE_TOKEN", "")


def handle_schedule_activated(event):
    """Handle schedule activation events."""
    logger.info("Finance event received: ScheduleActivated")
    WebhookService.send_finance_event_webhook("ScheduleActivated", event["payload"])


def handle_cleared_deposit(event):
    """Handle deposit clearance events."""
    logger.info("Finance event received: ClearedDeposit")
    WebhookService.send_finance_event_webhook("ClearedDeposit", event["payload"])


def handle_cleared_threshold(event):
    """Handle threshold clearance events."""
    logger.info("Finance event received: ClearedThreshold")
    WebhookService.send_finance_event_webhook("ClearedThreshold", event["payload"])


def handle_cleared_final(event):
    """Handle final clearance events."""
    logger.info("Finance event received: ClearedFinal")
    WebhookService.send_finance_event_webhook("ClearedFinal", event["payload"])


def handle_match_confirmed(event):
    """Handle confirmed matches."""
    logger.info("Finance event received: MatchConfirmed")
    WebhookService.send_finance_event_webhook("MatchConfirmed", event["payload"])


def handle_cleared_payment_confirmed(event):
    """Handle payment confirmations tied to journals."""
    logger.info("Finance event received: ClearedPaymentConfirmed")
    WebhookService.send_finance_event_webhook("ClearedPaymentConfirmed", event["payload"])


def handle_inbound_transaction_ingested(event):
    """
    Persist inbound transaction to Finance API (idempotent) and trigger matching.

    This keeps Finance as system-of-record; we forward canonical payload to the Finance ingestion endpoint.
    """
    payload = event["payload"]
    base = _finance_base()
    url = f"{base}/inbound-transactions/ingest_webhook/"
    headers = {
        "Authorization": f"Bearer {_finance_token()}",
        "Content-Type": "application/json",
        "Idempotency-Key": payload.get("idempotency_key", ""),
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=10)
    if resp.status_code not in (200, 201):
        logger.error("Finance ingestion failed: %s %s", resp.status_code, resp.text)
        return
    # Optionally kick off matching run
    match_url = f"{base}/reconciliation/propose_match/"
    try:
        requests.post(match_url, headers=headers, json={"inbound_transaction_id": payload.get("inbound_transaction_id")}, timeout=5)
    except Exception:  # pragma: no cover
        logger.warning("Matching proposal trigger failed for %s", payload.get("inbound_transaction_id"))


__all__ = [
    "handle_schedule_activated",
    "handle_cleared_deposit",
    "handle_cleared_threshold",
    "handle_cleared_final",
    "handle_match_confirmed",
    "handle_cleared_payment_confirmed",
    "handle_inbound_transaction_ingested",
]
