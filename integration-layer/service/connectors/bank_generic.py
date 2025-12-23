"""Generic bank API connector (token + HMAC webhook)."""

import hmac
import hashlib
from typing import Dict, Any, Optional, Tuple
from .payments_base import PaymentConnectorBase, SignatureError


class GenericBankConnector(PaymentConnectorBase):
    connector_code = "BANK_API_GENERIC"

    def __init__(self, signing_secret: str):
        self.signing_secret = signing_secret or ""

    def verify_webhook(self, headers: Dict[str, str], body: bytes) -> bool:
        signature = headers.get("X-Bank-Signature", "") or headers.get("X-Signature", "")
        if not signature:
            raise SignatureError("missing signature")
        expected = hmac.new(self.signing_secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise SignatureError("invalid signature")
        return True

    def normalize_webhook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        status_map = {"settled": "SETTLED", "completed": "SETTLED", "pending": "RECEIVED", "failed": "FAILED"}
        status = status_map.get(payload.get("status", "").lower(), "RECEIVED")
        return {
            "source_type": "GATEWAY_WEBHOOK",
            "source_id": payload.get("transaction_id"),
            "amount": payload.get("amount"),
            "currency": payload.get("currency", "KES"),
            "fee_amount": payload.get("fee_amount", "0"),
            "net_amount": payload.get("net_amount", payload.get("amount")),
            "status": status,
            "reference": payload.get("reference"),
            "payer_phone": payload.get("payer_phone", ""),
            "payer_name": payload.get("payer_name", ""),
            "narrative": payload.get("narrative", ""),
            "connector_version": "v1",
            "processor_version": "v1",
            "occurred_at": payload.get("transaction_date"),
            "idempotency_key": payload.get("idempotency_key") or payload.get("transaction_id"),
            "intent_id": payload.get("intent_id"),
        }

    def create_payment_intent(self, amount: str, currency: str, customer_reference: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        return {"provider_intent_id": f"bank-{customer_reference}"}

    def initiate_payout(self, amount: str, currency: str, destination: Dict[str, Any], metadata: Dict[str, Any]) -> Dict[str, Any]:
        return {"transfer_id": f"bank-tr-{metadata.get('request_id', '')}", "status": "PENDING"}

    def pull_statements(self, account: Dict[str, Any], start_date: str, end_date: str) -> Tuple[list, Optional[str]]:
        # Placeholder empty result
        return [], None
