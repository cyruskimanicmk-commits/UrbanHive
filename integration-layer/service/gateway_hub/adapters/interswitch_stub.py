"""Interswitch IPG adapter."""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any, Dict, Optional, Tuple

from integration_layer.service.gateway_hub.adapters.base import PaymentGatewayAdapter
import requests


class InterswitchAdapterStub(PaymentGatewayAdapter):
    provider_code = "interswitch_ipg"
    supports_refunds = True
    connector_version = "v1"

    @property
    def _client_id(self) -> str:
        return self.secrets.get("client_id", "")

    @property
    def _secret_key(self) -> str:
        return self.secrets.get("secret_key", "")

    @property
    def _base_url(self) -> str:
        return self.secrets.get("base_url", "https://sandbox.interswitchng.com")

    def _auth_header(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self._secret_key}", "Content-Type": "application/json"}

    def _sign(self, body: Dict[str, Any]) -> str:
        data = json.dumps(body, separators=(",", ":"), sort_keys=True)
        return hmac.new(self._secret_key.encode("utf-8"), data.encode("utf-8"), hashlib.sha256).hexdigest()

    def create_payment_request(
        self, amount: str, currency: str, customer_reference: str, schedule_line_ref: str, metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        payload = {
            "amount": int(float(amount) * 100),
            "currency": currency,
            "customerId": customer_reference,
            "transactionRef": schedule_line_ref,
            "redirectUrl": metadata.get("redirect_url"),
            "customerEmail": metadata.get("customer_email"),
        }
        headers = {**self._auth_header(), "Signature": self._sign(payload)}
        resp = requests.post(f"{self._base_url}/api/v2/purchases", json=payload, headers=headers, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        return {"provider_payment_id": data.get("transactionRef", schedule_line_ref), "payment_url": data.get("paymentUrl")}

    def verify_payment_status(self, provider_payment_id: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        headers = self._auth_header()
        resp = requests.get(f"{self._base_url}/api/v2/purchases/{provider_payment_id}", headers=headers, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        status = data.get("transactionStatus")
        return {
            "provider_tx_id": data.get("paymentId") or provider_payment_id,
            "status": status,
            "amount": str((data.get("amount") or 0) / 100),
            "currency": data.get("currency", "KES"),
            "reference": data.get("transactionRef"),
            "raw_payload": data,
        }

    def validate_webhook(self, headers: Dict[str, str], body: bytes) -> bool:
        signature = headers.get("Signature", "")
        computed = hmac.new(self._secret_key.encode("utf-8"), body, hashlib.sha256).hexdigest()
        return signature and hmac.compare_digest(signature, computed)

    def parse_webhook(self, headers: Dict[str, str], body: bytes) -> Dict[str, Any]:
        payload = json.loads(body.decode("utf-8"))
        amount = payload.get("amount", 0)
        fee_amount = payload.get("fee", 0)
        return {
            "provider_code": self.provider_code,
            "event": payload.get("event") or "payment.update",
            "provider_tx_id": payload.get("paymentId"),
            "amount": str(amount / 100 if isinstance(amount, (int, float)) else amount),
            "fee_amount": str(fee_amount / 100 if isinstance(fee_amount, (int, float)) else fee_amount),
            "net_amount": str((amount - fee_amount) / 100 if isinstance(amount, (int, float)) else amount),
            "currency": payload.get("currency", "KES"),
            "status": payload.get("transactionStatus"),
            "reference": payload.get("transactionRef"),
            "payer_phone": payload.get("customerId"),
            "raw_payload": payload,
        }

    def fetch_transactions(self, start_date: str, end_date: str, cursor: Optional[str] = None) -> Tuple[list, Optional[str]]:
        return [], None

    def fetch_settlement_batches(
        self, start_date: str, end_date: str, cursor: Optional[str] = None
    ) -> Tuple[list, Optional[str]]:
        return [], None

    def request_refund(self, original_provider_tx_id: str, amount: str, reason: str) -> Dict[str, Any]:
        payload = {
            "paymentId": original_provider_tx_id,
            "refundAmount": int(float(amount) * 100),
            "reason": reason,
        }
        headers = {**self._auth_header(), "Signature": self._sign(payload)}
        resp = requests.post(f"{self._base_url}/api/v2/refunds", json=payload, headers=headers, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        return {"status": data.get("status"), "refund_id": data.get("refundId"), "amount": amount}
