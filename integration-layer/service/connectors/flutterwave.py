"""Flutterwave payments connector."""

import hmac
import hashlib
from typing import Dict, Any, Optional, Tuple
from .payments_base import PaymentConnectorBase, SignatureError


class FlutterwaveConnector(PaymentConnectorBase):
    connector_code = "FLUTTERWAVE"

    def __init__(self, signing_secret: str):
        self.signing_secret = signing_secret or ""

    def verify_webhook(self, headers: Dict[str, str], body: bytes) -> bool:
        signature = headers.get("verif-hash") or headers.get("X-Signature", "")
        if not signature:
            raise SignatureError("missing signature")
        expected = hmac.new(self.signing_secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise SignatureError("invalid signature")
        return True

    def normalize_webhook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        data = payload.get("data", payload)
        status = "SETTLED" if data.get("status") in ("successful", "completed") else "RECEIVED"
        amount = str(data.get("amount") or data.get("charged_amount"))
        fee = str(data.get("app_fee") or data.get("fee", 0))
        net = str(float(amount) - float(fee))
        return {
            "source_type": "GATEWAY_WEBHOOK",
            "source_id": data.get("id") or data.get("tx_ref"),
            "amount": amount,
            "currency": data.get("currency", "KES"),
            "fee_amount": fee,
            "net_amount": net,
            "status": status,
            "reference": data.get("tx_ref") or data.get("flw_ref"),
            "payer_phone": data.get("customer", {}).get("phone_number", ""),
            "payer_name": data.get("customer", {}).get("name", ""),
            "narrative": data.get("narration", ""),
            "connector_version": "v1",
            "processor_version": "v1",
            "occurred_at": data.get("created_at"),
            "idempotency_key": data.get("tx_ref") or data.get("id"),
            "intent_id": data.get("meta", {}).get("payment_intent_id"),
        }

    def create_payment_intent(self, amount: str, currency: str, customer_reference: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        # Placeholder: real call would POST to Flutterwave /payments
        return {
            "provider_intent_id": f"fw-{customer_reference}",
            "checkout_link": metadata.get("return_url", ""),
        }

    def initiate_payout(self, amount: str, currency: str, destination: Dict[str, Any], metadata: Dict[str, Any]) -> Dict[str, Any]:
        # Placeholder for transfer initiation
        return {"transfer_id": f"fw-tr-{metadata.get('request_id', '')}", "status": "PENDING"}

    def pull_statements(self, account: Dict[str, Any], start_date: str, end_date: str) -> Tuple[list, Optional[str]]:
        # Placeholder pull: return empty
        return [], None
