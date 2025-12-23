import pytest
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_mpesa_stk_push_requires_auth():
    """
    STK initiation endpoint should require authentication (IsAuthenticated).
    """
    client = APIClient()
    url = "/api/payments/mpesa/stk-push/"
    resp = client.post(
        url,
        data={"booking_id": "dummy", "amount_kes": 1000, "phone": "254700000000"},
        format="json",
    )
    assert resp.status_code in (401, 403)
