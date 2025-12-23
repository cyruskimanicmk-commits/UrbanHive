"""Kora adapter (collections, refunds)."""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any, Dict, Optional, Tuple

from integration_layer.service.gateway_hub.adapters.base import PaymentGatewayAdapter
import requests


class KoraAdapterStub(PaymentGatewayAdapter):
    provider_code = "kora"
    supports_refunds = True
    supports_push_prompt = False
    connector_version = "v1"

    @property
    def _secret_key(self) -> str:
        return self.secrets.get("secret_key", "")

    @property
    def _public_key(self) -> str:
        return self.secrets.get("public_key", "")

    @property
    def _base_url(self) -> str:
        return self.secrets.get("base_url", "https://api.korahq.com")

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self._secret_key}", "Content-Type": "application/json"}

    def _sign(self, payload: bytes) -> str:
        return hmac.new(self._secret_key.encode("utf-8"), payload, hashlib.sha256).hexdigest()

    def create_payment_request(
        self, amount: str, currency: str, customer_reference: str, schedule_line_ref: str, metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        payload = {
            "amount": amount,
            "currency": currency,
            "customer": {"email": metadata.get("customer_email"), "name": metadata.get("customer_name", ""), "reference": customer_reference},
            "reference": schedule_line_ref,
            "redirect_url": metadata.get("redirect_url"),
        }
        resp = requests.post(f"{self._base_url}/charges", json=payload, headers=self._headers(), timeout=30)
        resp.raise_for_status()
        data = resp.json().get("data", {})
        return {"provider_payment_id": data.get("reference", schedule_line_ref), "payment_url": data.get("checkout_url")}

    def verify_payment_status(self, provider_payment_id: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        resp = requests.get(f"{self._base_url}/charges/{provider_payment_id}", headers=self._headers(), timeout=15)
        resp.raise_for_status()
        data = resp.json().get("data", {})
        return {
            "provider_tx_id": data.get("id") or provider_payment_id,
            "status": data.get("status"),
            "amount": str(data.get("amount") or metadata.get("amount", "0")),
            "currency": data.get("currency", "KES"),
            "reference": data.get("reference"),
            "raw_payload": data,
        }

    def validate_webhook(self, headers: Dict[str, str], body: bytes) -> bool:
        signature = headers.get("x-kora-signature", "")
        computed = self._sign(body)
        return signature and hmac.compare_digest(signature, computed)

    def parse_webhook(self, headers: Dict[str, str], body: bytes) -> Dict[str, Any]:
        payload = json.loads(body.decode("utf-8"))
        data = payload.get("data", payload)
        amount = data.get("amount", "0")
        fee_amount = data.get("fees", "0")
        return {
            "provider_code": self.provider_code,
            "event": payload.get("event") or "payment.update",
            "provider_tx_id": data.get("id"),
            "amount": str(amount),
            "fee_amount": str(fee_amount),
            "net_amount": str(float(amount) - float(fee_amount)),
            "currency": data.get("currency", "KES"),
            "status": data.get("status"),
            "reference": data.get("reference"),
            "payer_phone": data.get("customer", {}).get("phone"),
            "raw_payload": payload,
        }

    def fetch_transactions(self, start_date: str, end_date: str, cursor: Optional[str] = None) -> Tuple[list, Optional[str]]:
        return [], None

    def fetch_settlement_batches(
        self, start_date: str, end_date: str, cursor: Optional[str] = None
    ) -> Tuple[list, Optional[str]]:
        return [], None

    def request_refund(self, original_provider_tx_id: str, amount: str, reason: str) -> Dict[str, Any]:
        payload = {"charge_id": original_provider_tx_id, "amount": amount, "reason": reason}
        resp = requests.post(f"{self._base_url}/refunds", json=payload, headers=self._headers(), timeout=20)
        resp.raise_for_status()
        data = resp.json().get("data", {})
        return {"status": data.get("status"), "refund_id": data.get("id"), "amount": amount}
