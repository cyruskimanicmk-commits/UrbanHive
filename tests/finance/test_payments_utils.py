import os
import hmac
import hashlib
import pytest

from finance.services.payments_service import resolve_secret, SignatureVerifier
from connectors.flutterwave import FlutterwaveConnector
from connectors.bank_generic import GenericBankConnector


@pytest.mark.parametrize(
    "env_val,ref,expected",
    [
        ("super-secret", "TEST_SECRET_REF", "super-secret"),
        (None, "raw-secret", "raw-secret"),
    ],
)
def test_resolve_secret(monkeypatch, env_val, ref, expected):
    if env_val is None:
        monkeypatch.delenv("TEST_SECRET_REF", raising=False)
    else:
        monkeypatch.setenv("TEST_SECRET_REF", env_val)
    assert resolve_secret(ref) == expected


def test_signature_verifier_valid():
    secret = "abc123"
    body = b"payload"
    sig = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    assert SignatureVerifier.verify(signature=sig, body=body, secret=secret)


def test_flutterwave_normalize_and_verify():
    secret = "hook"
    connector = FlutterwaveConnector(signing_secret=secret)
    payload = {
        "data": {
            "id": "tx-1",
            "status": "successful",
            "amount": 100,
            "currency": "KES",
            "app_fee": 2,
            "tx_ref": "ref-123",
            "customer": {"phone_number": "2547", "name": "Jane"},
            "narration": "Payment",
            "created_at": "2025-01-01T00:00:00Z",
            "meta": {"payment_intent_id": None},
        }
    }
    norm = connector.normalize_webhook(payload)
    assert norm["source_id"] == "tx-1"
    assert norm["status"] == "SETTLED"
    body = b"body"
    sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert connector.verify_webhook({"verif-hash": sig}, body) is True


def test_generic_bank_normalize_and_verify():
    secret = "bank"
    connector = GenericBankConnector(signing_secret=secret)
    payload = {
        "transaction_id": "b-1",
        "status": "settled",
        "amount": "50.00",
        "currency": "KES",
        "reference": "REF",
        "idempotency_key": "idem-1",
    }
    norm = connector.normalize_webhook(payload)
    assert norm["source_id"] == "b-1"
    assert norm["status"] == "SETTLED"
    body = b"bank-body"
    sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert connector.verify_webhook({"X-Bank-Signature": sig}, body)
