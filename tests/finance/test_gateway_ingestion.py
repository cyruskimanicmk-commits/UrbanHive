import pytest
from decimal import Decimal

from finance.services.gateway_ingestion_service import GatewayIngestionService
from finance.models.gateway_ingestion import InboundTransactionVault


@pytest.mark.django_db
def test_ingest_webhook_idempotent():
    payload = {
        "provider_code": "paystack",
        "provider_tx_id": "tx123",
        "amount": "1000",
        "fee_amount": "0",
        "net_amount": "1000",
        "currency": "KES",
        "reference": "REF123",
        "payer_phone": "254700000001",
        "idempotency_key": "idem-1",
    }

    first = GatewayIngestionService.ingest_webhook_payload(payload)
    second = GatewayIngestionService.ingest_webhook_payload(payload)

    assert first.id == second.id
    assert InboundTransactionVault.objects.count() == 1
    assert InboundTransactionVault.objects.get(id=first.id).amount == Decimal("1000")
