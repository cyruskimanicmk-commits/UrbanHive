"""
Celery tasks for async processing (integration queue).
"""
from celery import shared_task
from celery.exceptions import Retry
import logging
from datetime import date, timedelta

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def sync_lead_to_crm_task(self, lead_id, provider_name=None):
    """Sync lead to CRM (supports multiple CRMs)."""
    try:
        from connectors.registry import ConnectorRegistry
        from core.models.lead import Lead

        lead = Lead.objects.get(id=lead_id)

        if provider_name:
            connector = ConnectorRegistry.get_crm_connector(provider_name)
            if connector:
                connector.sync_lead(lead)
                logger.info(f"Successfully synced lead {lead_id} to {provider_name}")
        else:
            connectors = ConnectorRegistry.get_all_crm_connectors()
            for connector in connectors:
                try:
                    connector.sync_lead(lead)
                    logger.info(f"Successfully synced lead {lead_id} to {connector.provider_name}")
                except Exception as exc:
                    logger.error(f"Error syncing lead {lead_id} to {connector.provider_name}: {exc}")
    except Exception as exc:
        logger.error(f"Error syncing lead {lead_id} to CRM: {exc}")
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def sync_lead_to_zoho_task(self, lead_id):
    """Sync lead to Zoho CRM (backward compatibility)."""
    return sync_lead_to_crm_task(lead_id, provider_name="zoho_crm")


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def create_project_tasks_task(self, lead_id, provider_name=None):
    """Create tasks in project management system for new lead."""
    try:
        from connectors.registry import ConnectorRegistry
        from core.models.lead import Lead

        lead = Lead.objects.get(id=lead_id)

        if provider_name:
            connector = ConnectorRegistry.get_pm_connector(provider_name)
            if connector:
                connector.create_onboarding_tasks(lead)
                logger.info(f"Successfully created {provider_name} tasks for lead {lead_id}")
        else:
            connectors = ConnectorRegistry.get_all_pm_connectors()
            for connector in connectors:
                try:
                    connector.create_onboarding_tasks(lead)
                    logger.info(f"Successfully created {connector.provider_name} tasks for lead {lead_id}")
                except Exception as exc:
                    logger.error(f"Error creating {connector.provider_name} tasks for lead {lead_id}: {exc}")
    except Exception as exc:
        logger.error(f"Error creating project tasks for lead {lead_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def create_zoho_project_tasks_task(self, lead_id):
    """Create tasks in Zoho Projects for new lead (backward compatibility)."""
    return create_project_tasks_task(lead_id, provider_name="zoho_projects")


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def forward_event_task(self, event_id):
    """Forward event to external analytics services."""
    try:
        from core.models.events import Event
        from connectors.meta.conversions_api import MetaConversionsAPI
        from connectors.google.ads import GoogleAdsConnector

        event = Event.objects.get(id=event_id)

        meta_api = MetaConversionsAPI()
        meta_api.send_event(event)

        if event.gclid:
            google_ads = GoogleAdsConnector()
            google_ads.send_conversion(event)

        logger.info(f"Successfully forwarded event {event_id}")
    except Exception as exc:
        logger.error(f"Error forwarding event {event_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_zoho_webhook_task(self, payload_json):
    """Process Zoho webhook payload."""
    try:
        import json
        from connectors.zoho.webhook import process_zoho_webhook

        payload = json.loads(payload_json)
        process_zoho_webhook(payload)

        logger.info("Successfully processed Zoho webhook")
    except Exception as exc:
        logger.error(f"Error processing Zoho webhook: {exc}")
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_hubspot_webhook_task(self, payload_json):
    """Process HubSpot webhook payload."""
    try:
        import json
        from connectors.hubspot.webhook import process_hubspot_webhook

        payload = json.loads(payload_json)
        process_hubspot_webhook(payload)

        logger.info("Successfully processed HubSpot webhook")
    except Exception as exc:
        logger.error(f"Error processing HubSpot webhook: {exc}")
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def publish_social_post_task(self, draft_id, user_id):
    """Publish social post to platforms."""
    try:
        from connectors.meta.publisher import MetaPublisher
        from connectors.linkedin.publisher import LinkedInPublisher

        logger.info(f"Publishing social post {draft_id} by user {user_id}")
    except Exception as exc:
        logger.error(f"Error publishing social post {draft_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task
def process_outbox_messages():
    """Process outbox messages (runs periodically)."""
    from core.models.outbox import OutboxMessage
    from django.utils import timezone
    from integration_layer.core.services.event_processor import dispatch_outbox_message

    messages = (
        OutboxMessage.objects.select_for_update(skip_locked=True)
        .filter(status="pending")
        .order_by("created_at")[:100]
    )

    for message in messages:
        message.status = "processing"
        message.save(update_fields=["status"])

        try:
            dispatch_outbox_message(message)
            message.status = "processed"
            message.processed_at = timezone.now()
            message.save(update_fields=["status", "processed_at"])
        except Exception as exc:
            logger.error(f"Error processing outbox message {message.id}: {exc}")
            message.status = "failed"
            message.error_message = str(exc)
            message.retry_count += 1
            if message.retry_count >= message.max_retries:
                logger.error(f"Outbox message {message.id} exceeded max retries")
            message.save(update_fields=["status", "error_message", "retry_count"])


@shared_task(bind=True, max_retries=3, default_retry_delay=120)
def replay_dlq_task(self, topic="finance.ingestion", limit=100):
    """Replay DLQ entries for a topic."""
    from integration_queue.dlq import drain
    from django.conf import settings
    import requests
    from django.utils import timezone

    entries = drain(topic)
    finance_base = getattr(settings, "FINANCE_API_BASE", "http://localhost:8000/finance/v1")
    url = f"{finance_base}/inbound-transactions/ingest_webhook/"
    headers = {
        "Authorization": f"Bearer {getattr(settings, 'FINANCE_SERVICE_TOKEN', '')}",
        "Content-Type": "application/json",
    }
    for entry in entries[:limit]:
        try:
            resp = requests.post(url, headers=headers, json=entry.payload, timeout=10)
            if resp.status_code not in (200, 201):
                raise RuntimeError(f"status {resp.status_code}")
            entry.replay_status = "REPLAYED"
            entry.replayed_at = timezone.now()
            entry.save(update_fields=["replay_status", "replayed_at"])
        except Exception as exc:
            logger.error("DLQ replay failed for %s: %s", entry.id, exc)
            entry.replay_status = "FAILED"
            entry.error_message = str(exc)
            entry.save(update_fields=["replay_status", "error_message"])
            raise self.retry(exc=exc)


# Payments / Banking tasks


@shared_task(bind=True, max_retries=3, default_retry_delay=120)
def pull_bank_statements_task(self, connector_code, account_payload: dict, days_back: int = 1):
    """Scheduled statement pull via connector; forwards lines to Finance API."""
    try:
        from connectors.bank_generic import GenericBankConnector
        from connectors.flutterwave import FlutterwaveConnector
        from django.conf import settings
        import requests

        signing_secret = getattr(settings, "BANK_WEBHOOK_SECRET", "")
        connector = GenericBankConnector(signing_secret) if connector_code == "BANK_API_GENERIC" else FlutterwaveConnector(signing_secret)

        end_date = date.today()
        start_date = end_date - timedelta(days=days_back)
        lines, _ = connector.pull_statements(account_payload, start_date.isoformat(), end_date.isoformat())

        finance_base = getattr(settings, "FINANCE_API_BASE", "http://localhost:8000/api/finance")
        url = f"{finance_base}/statement-lines/upload/"
        headers = {
            "Authorization": f"Bearer {getattr(settings, 'FINANCE_SERVICE_TOKEN', '')}",
            "Content-Type": "application/json",
        }
        for line in lines:
            requests.post(url, headers=headers, json=line, timeout=10)
    except Exception as exc:
        logger.error("Error pulling statements: %s", exc)
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def retry_webhook_delivery_task(self, payload: dict, connector_code: str):
    """Retry forwarding webhook payload to Finance ingestion endpoint."""
    try:
        from django.conf import settings
        import requests

        finance_base = getattr(settings, "FINANCE_API_BASE", "http://localhost:8000/api/finance")
        url = f"{finance_base}/external-transactions/webhook/"
        headers = {
            "Authorization": f"Bearer {getattr(settings, 'FINANCE_SERVICE_TOKEN', '')}",
            "Content-Type": "application/json",
            "X-Connector": connector_code,
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=10)
        if resp.status_code not in (200, 201):
            raise RuntimeError(f"status {resp.status_code}")
    except Exception as exc:
        logger.error("Webhook retry failed: %s", exc)
        raise self.retry(exc=exc)
