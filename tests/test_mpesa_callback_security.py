import hmac
import hashlib
import pytest
from django.urls import reverse
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_mpesa_callback_rejects_invalid_signature(settings):
    """
    The callback must fail closed when signature is missing/invalid.
    """
    settings.MPESA_WEBHOOK_SECRET = "test-secret"
    client = APIClient()
    # No signature header
    url = "/api/payments/mpesa/callback/"
    resp = client.post(url, data={}, format="json")
    assert resp.status_code == 403


@pytest.mark.django_db
def test_mpesa_callback_accepts_valid_signature_but_still_requires_payload(settings):
    """
    With a valid signature, the view proceeds to payload parsing.
    Since payload is empty, it will return failed status but not 403.
    """
    settings.MPESA_WEBHOOK_SECRET = "test-secret"
    client = APIClient()
    body = b'{"Body":{}}'
    signature = hmac.new(settings.MPESA_WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    url = "/api/payments/mpesa/callback/"
    resp = client.post(
        url,
        data=body,
        content_type="application/json",
        HTTP_X_MPESA_SIGNATURE=signature,
    )
    # Signature passes; view continues and returns 200 with failed status because payload is empty
    assert resp.status_code == 200
    assert resp.json().get("status") in {"failed", "success", "duplicate"}
