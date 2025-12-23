from django.core.management.base import BaseCommand, CommandError
from integration_queue.models import DeadLetterEntry
import requests
import logging
from django.utils import timezone

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Replay DLQ entries for finance ingestion"

    def add_arguments(self, parser):
        parser.add_argument("--topic", default="finance.ingestion")
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        topic = options["topic"]
        limit = options["limit"]
        entries = DeadLetterEntry.objects.filter(topic=topic, replay_status="PENDING").order_by("created_at")[:limit]
        if not entries:
            self.stdout.write(self.style.SUCCESS("No DLQ entries to replay"))
            return
        for entry in entries:
            try:
                self._replay(entry)
                entry.replay_status = "REPLAYED"
                entry.replayed_at = timezone.now()
                entry.save(update_fields=["replay_status", "replayed_at"])
                self.stdout.write(self.style.SUCCESS(f"Replayed {entry.id}"))
            except Exception as exc:
                entry.replay_status = "FAILED"
                entry.error_message = str(exc)
                entry.save(update_fields=["replay_status", "error_message"])
                logger.error("Failed to replay DLQ %s: %s", entry.id, exc)
                raise CommandError(f"Failed to replay {entry.id}: {exc}")

    def _replay(self, entry: DeadLetterEntry):
        from django.conf import settings
        finance_base = getattr(settings, "FINANCE_API_BASE", "http://localhost:8000/finance/v1")
        url = f"{finance_base}/inbound-transactions/ingest_webhook/"
        headers = {
            "Authorization": f"Bearer {getattr(settings, 'FINANCE_SERVICE_TOKEN', '')}",
            "Content-Type": "application/json",
        }
        resp = requests.post(url, headers=headers, json=entry.payload, timeout=10)
        if resp.status_code not in (200, 201):
            raise RuntimeError(f"Replay failed: {resp.status_code} {resp.text}")
