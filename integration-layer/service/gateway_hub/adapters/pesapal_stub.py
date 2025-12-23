"""Pesapal adapter implementation (payments + webhook + status)."""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any, Dict, Optional, Tuple

import requests

from integration_layer.service.gateway_hub.adapters.base import PaymentGatewayAdapter


class PesapalAdapter(PaymentGatewayAdapter):
    provider_code = "pesapal"
    supports_refunds = False
    supports_push_prompt = False
    connector_version = "v1"

    @property
    def _consumer_key(self) -> str:
        return self.secrets.get("consumer_key", "")

    @property
    def _consumer_secret(self) -> str:
        return self.secrets.get("consumer_secret", "")

    @property
    def _base_url(self) -> str:
        return self.secrets.get("base_url", "https://pay.pesapal.com")

    @property
    def _callback_url(self) -> str:
        return self.secrets.get("callback_url", "")

    @property
    def _ipn_id(self) -> str:
        return self.secrets.get("ipn_id", "")

    def _auth_header(self) -> Dict[str, str]:
        resp = requests.post(
            f"{self._base_url}/api/Auth/RequestToken",
            json={"consumer_key": self._consumer_key, "consumer_secret": self._consumer_secret},
            timeout=15,
        )
        resp.raise_for_status()
        token = resp.json().get("token")
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    def create_payment_request(
        self, amount: str, currency: str, customer_reference: str, schedule_line_ref: str, metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        headers = self._auth_header()
        payload = {
            "id": schedule_line_ref,
            "currency": currency,
            "amount": amount,
            "description": metadata.get("description", "Land payment"),
            "callback_url": self._callback_url,
            "notification_id": self._ipn_id,
            "billing_address": {
                "email_address": metadata.get("customer_email"),
                "phone_number": metadata.get("customer_phone"),
                "first_name": metadata.get("customer_first_name", ""),
                "last_name": metadata.get("customer_last_name", ""),
            },
        }
        resp = requests.post(f"{self._base_url}/api/Transactions/SubmitOrderRequest", headers=headers, json=payload, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        return {
            "provider_payment_id": data.get("order_tracking_id"),
            "redirect_url": data.get("redirect_url"),
            "merchant_reference": schedule_line_ref,
        }

    def verify_payment_status(self, provider_payment_id: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        headers = self._auth_header()
        resp = requests.get(
            f"{self._base_url}/api/Transactions/GetTransactionStatus",
            headers=headers,
            params={"orderTrackingId": provider_payment_id},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        status = data.get("status")
        amount = data.get("amount")
        return {
            "provider_tx_id": data.get("merchant_reference") or provider_payment_id,
            "provider_payment_id": provider_payment_id,
            "status": status,
            "amount": str(amount) if amount is not None else None,
            "currency": data.get("currency"),
            "reference": data.get("merchant_reference"),
            "raw_payload": data,
        }

    def validate_webhook(self, headers: Dict[str, str], body: bytes) -> bool:
        # Pesapal IPN does not always sign; when configured, use X-Pesapal-Signature header with shared secret
        secret = self.secrets.get("ipn_signature_secret", "")
        signature = headers.get("X-Pesapal-Signature", "")
        if not secret or not signature:
            return True  # best-effort if no signature provided
        computed = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(signature, computed)

    def parse_webhook(self, headers: Dict[str, str], body: bytes) -> Dict[str, Any]:
        payload = json.loads(body.decode("utf-8"))
        data = payload.get("Data", payload)
        amount = data.get("Amount", data.get("amount", "0"))
        fee_amount = data.get("Fee", "0")
        return {
            "provider_code": self.provider_code,
            "event": payload.get("EventType") or "payment.update",
            "provider_tx_id": data.get("OrderTrackingId") or data.get("OrderTrackingId".lower()),
            "amount": str(amount),
            "fee_amount": str(fee_amount),
            "net_amount": str(float(amount) - float(fee_amount)),
            "currency": data.get("Currency", "KES"),
            "status": data.get("Status", data.get("status")),
            "reference": data.get("MerchantReference") or data.get("merchant_reference"),
            "payer_phone": data.get("PhoneNumber", data.get("phone_number")),
            "raw_payload": payload,
        }

    def fetch_transactions(self, start_date: str, end_date: str, cursor: Optional[str] = None) -> Tuple[list, Optional[str]]:
        # Pesapal provides status per order; no bulk listing in public docs. Return empty to rely on webhooks.
        return [], None

    def fetch_settlement_batches(
        self, start_date: str, end_date: str, cursor: Optional[str] = None
    ) -> Tuple[list, Optional[str]]:
        return [], None
