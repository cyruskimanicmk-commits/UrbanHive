import json
import pytest
from core.models import OutboxMessage
from core.services.event_processor import dispatch_outbox_message
from consumers import CONSUMER_REGISTRY


class DummyWebhookSink:
    seen = []

    @classmethod
    def send(cls, event_type, payload):
        cls.seen.append((event_type, payload))


@pytest.fixture(autouse=True)
def stub_webhook(monkeypatch):
    # Patch WebhookService for finance consumers
    from consumers import finance_consumers

    def fake_send(event_type, payload):
        DummyWebhookSink.send(event_type, payload)

    monkeypatch.setattr(finance_consumers.WebhookService, "send_finance_event_webhook", fake_send)
    yield
    DummyWebhookSink.seen.clear()


@pytest.mark.django_db
def test_outbox_dispatches_to_consumer():
    payload = {"deal_id": "d1", "receipt_id": "r1"}
    msg = OutboxMessage.objects.create(event_type="MatchConfirmed", payload=payload, status="pending")
    # Ensure registry has handler
    assert "MatchConfirmed" in CONSUMER_REGISTRY
    dispatch_outbox_message(msg)
    assert ("MatchConfirmed", payload) in DummyWebhookSink.seen
