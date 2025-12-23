import json
import pytest
from django.test import RequestFactory, override_settings

from connectors.finance_ingestion import FinanceIngestionWebhookView
from integration_queue import dlq


@pytest.fixture
def rf():
    return RequestFactory()


def sign(body: bytes, secret: str):
    import hmac, hashlib

    return hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


@override_settings(FINANCE_INGESTION_WEBHOOK_SECRET="secret")
def test_webhook_signature_pass(rf, monkeypatch):
    body = json.dumps({"source_id": "A1", "amount": 100, "idempotency_key": "k"}).encode()
    sig = sign(body, "secret")
    req = rf.post("/hook", body, content_type="application/json", HTTP_X_SIGNATURE=sig)

    called = {}

    def fake_forward(self, payload):
        called["payload"] = payload
        return {"ok": True}

    monkeypatch.setattr(FinanceIngestionWebhookView, "_forward_to_finance", fake_forward)
    resp = FinanceIngestionWebhookView.as_view()(req)
    assert resp.status_code == 201
    assert called["payload"]["source_id"] == "A1"


@override_settings(FINANCE_INGESTION_WEBHOOK_SECRET="secret")
def test_webhook_signature_fail(rf):
    body = b'{"source_id": "A1"}'
    req = rf.post("/hook", body, content_type="application/json", HTTP_X_SIGNATURE="bad")
    resp = FinanceIngestionWebhookView.as_view()(req)
    assert resp.status_code == 401


@override_settings(FINANCE_INGESTION_WEBHOOK_SECRET="secret")
def test_webhook_dlq_on_failure(rf, monkeypatch):
    dlq.drain()
    body = json.dumps({"source_id": "A2", "amount": 100, "idempotency_key": "k2"}).encode()
    sig = sign(body, "secret")
    req = rf.post("/hook", body, content_type="application/json", HTTP_X_SIGNATURE=sig)

    def fail_forward(self, payload):
        raise RuntimeError("boom")

    monkeypatch.setattr(FinanceIngestionWebhookView, "_forward_to_finance", fail_forward)
    resp = FinanceIngestionWebhookView.as_view()(req)
    assert resp.status_code == 202
    dlq_items = dlq.drain()
    assert any(item["reason"] == "boom" for item in dlq_items)
