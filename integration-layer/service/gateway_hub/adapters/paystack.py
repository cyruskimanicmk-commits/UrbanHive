"""Paystack adapter implementation."""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any, Dict, Optional, Tuple

import requests

from integration_layer.service.gateway_hub.adapters.base import PaymentGatewayAdapter


class PaystackAdapter(PaymentGatewayAdapter):
    provider_code = "paystack"
    supports_refunds = True
    supports_push_prompt = False
    connector_version = "v1"

    @property
    def _secret(self) -> str:
        return self.secrets.get("secret_key", "")

    @property
    def _public(self) -> str:
        return self.secrets.get("public_key", "")

    @property
    def _base_url(self) -> str:
        return self.secrets.get("base_url", "https://api.paystack.co")

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self._secret}", "Content-Type": "application/json"}

    def create_payment_request(
        self, amount: str, currency: str, customer_reference: str, schedule_line_ref: str, metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        payload = {
            "amount": int(float(amount) * 100),
            "currency": currency,
            "reference": schedule_line_ref,
            "email": metadata.get("customer_email", "customer@example.com"),
            "metadata": {**metadata, "schedule_line_ref": schedule_line_ref, "customer_reference": customer_reference},
        }
        resp = requests.post(f"{self._base_url}/transaction/initialize", headers=self._headers(), json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json().get("data", {})
        return {
            "provider_payment_id": data.get("reference"),
            "authorization_url": data.get("authorization_url"),
            "access_code": data.get("access_code"),
        }

    def verify_payment_status(self, provider_payment_id: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        resp = requests.get(f"{self._base_url}/transaction/verify/{provider_payment_id}", headers=self._headers(), timeout=20)
        resp.raise_for_status()
        data = resp.json().get("data", {})
        status = "success" if data.get("status") == "success" else "pending"
        return {
            "provider_tx_id": data.get("id"),
            "provider_payment_id": provider_payment_id,
            "status": status,
            "amount": str((data.get("amount") or 0) / 100),
            "currency": data.get("currency", "KES"),
            "reference": data.get("reference"),
            "fee_amount": str((data.get("fees") or 0) / 100),
        }

    def validate_webhook(self, headers: Dict[str, str], body: bytes) -> bool:
        signature = headers.get("x-paystack-signature", "")
        if not signature or not self._secret:
            return False
        computed = hmac.new(self._secret.encode("utf-8"), body, hashlib.sha512).hexdigest()
        return hmac.compare_digest(signature, computed)

    def parse_webhook(self, headers: Dict[str, str], body: bytes) -> Dict[str, Any]:
        payload = json.loads(body.decode("utf-8"))
        event = payload.get("event")
        data = payload.get("data", {})
        amount = str((data.get("amount") or 0) / 100)
        fee_amount = str((data.get("fees") or 0) / 100)
        return {
            "provider_code": self.provider_code,
            "event": event,
            "provider_tx_id": str(data.get("id")),
            "amount": amount,
            "fee_amount": fee_amount,
            "net_amount": str(float(amount) - float(fee_amount)),
            "currency": data.get("currency", "KES"),
            "status": data.get("status"),
            "reference": data.get("reference"),
            "payer_phone": data.get("customer", {}).get("phone"),
            "raw_payload": payload,
        }

    def fetch_transactions(self, start_date: str, end_date: str, cursor: Optional[str] = None) -> Tuple[list, Optional[str]]:
        params = {"from": start_date, "to": end_date}
        if cursor:
            params["page"] = cursor
        resp = requests.get(f"{self._base_url}/transaction", headers=self._headers(), params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json().get("data", [])
        next_cursor = str(int(cursor or "1") + 1) if data else None
        normalized = [
            {
                "provider_tx_id": str(item.get("id")),
                "amount": str((item.get("amount") or 0) / 100),
                "currency": item.get("currency", "KES"),
                "status": item.get("status"),
                "reference": item.get("reference"),
                "occurred_at": item.get("transaction_date"),
                "raw_payload": item,
            }
            for item in data
        ]
        return normalized, next_cursor

    def fetch_settlement_batches(
        self, start_date: str, end_date: str, cursor: Optional[str] = None
    ) -> Tuple[list, Optional[str]]:
        # Paystack settlement not exposed; placeholder for reconciliation via transactions
        return [], None

    def request_refund(self, original_provider_tx_id: str, amount: str, reason: str) -> Dict[str, Any]:
        payload = {"transaction": original_provider_tx_id, "amount": int(float(amount) * 100), "customer_note": reason}
        resp = requests.post(f"{self._base_url}/refund", headers=self._headers(), json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json().get("data", {})
        return {"refund_id": data.get("id"), "status": data.get("status"), "amount": amount}
