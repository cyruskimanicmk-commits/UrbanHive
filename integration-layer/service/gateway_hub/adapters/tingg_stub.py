"""Tingg by Cellulant adapter."""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any, Dict, Optional, Tuple

from integration_layer.service.gateway_hub.adapters.base import PaymentGatewayAdapter
import requests


class TinggAdapterStub(PaymentGatewayAdapter):
    provider_code = "tingg"
    supports_refunds = True
    supports_push_prompt = True
    connector_version = "v1"

    @property
    def _api_key(self) -> str:
        return self.secrets.get("api_key", "")

    @property
    def _merchant_code(self) -> str:
        return self.secrets.get("merchant_code", "")

    @property
    def _service_code(self) -> str:
        return self.secrets.get("service_code", "")

    @property
    def _base_url(self) -> str:
        return self.secrets.get("base_url", "https://api.tingg.africa")

    def _sign(self, payload: Dict[str, Any]) -> str:
        secret = self.secrets.get("client_secret", "")
        data = json.dumps(payload, separators=(",", ":"), sort_keys=True)
        return hmac.new(secret.encode("utf-8"), data.encode("utf-8"), hashlib.sha256).hexdigest()

    def create_payment_request(
        self, amount: str, currency: str, customer_reference: str, schedule_line_ref: str, metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        payload = {
            "merchantTransactionID": schedule_line_ref,
            "requestAmount": amount,
            "currencyCode": currency,
            "accountNumber": metadata.get("customer_phone"),
            "customerFirstName": metadata.get("customer_first_name", ""),
            "customerLastName": metadata.get("customer_last_name", ""),
            "serviceCode": self._service_code,
            "countryCode": metadata.get("country_code", "KE"),
            "languageCode": "en",
            "payerClientCode": self._merchant_code,
            "msisdn": metadata.get("customer_phone"),
            "email": metadata.get("customer_email"),
            "callbackUrl": metadata.get("callback_url"),
        }
        signature = self._sign(payload)
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {self._api_key}", "signature": signature}
        resp = requests.post(f"{self._base_url}/paymentgateway/initiate", json=payload, headers=headers, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        return {
            "provider_payment_id": data.get("merchantTransactionID", schedule_line_ref),
            "payment_url": data.get("paymentLink"),
        }

    def verify_payment_status(self, provider_payment_id: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        payload = {"merchantTransactionID": provider_payment_id, "serviceCode": self._service_code}
        signature = self._sign(payload)
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {self._api_key}", "signature": signature}
        resp = requests.post(f"{self._base_url}/paymentgateway/checkstatus", json=payload, headers=headers, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        return {
            "provider_tx_id": data.get("transactionID") or provider_payment_id,
            "status": data.get("transactionStatus"),
            "amount": str(data.get("requestAmount", metadata.get("amount", "0"))),
            "currency": data.get("currencyCode", "KES"),
            "reference": data.get("merchantTransactionID"),
            "raw_payload": data,
        }

    def validate_webhook(self, headers: Dict[str, str], body: bytes) -> bool:
        provided = headers.get("signature", "")
        if not provided:
            return False
        computed = hmac.new(self.secrets.get("client_secret", "").encode("utf-8"), body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(provided, computed)

    def parse_webhook(self, headers: Dict[str, str], body: bytes) -> Dict[str, Any]:
        payload = json.loads(body.decode("utf-8"))
        amount = payload.get("requestAmount", "0")
        fee_amount = payload.get("fee", "0")
        return {
            "provider_code": self.provider_code,
            "event": payload.get("eventType", "payment.update"),
            "provider_tx_id": payload.get("transactionID") or payload.get("merchantTransactionID"),
            "amount": str(amount),
            "fee_amount": str(fee_amount),
            "net_amount": str(float(amount) - float(fee_amount)),
            "currency": payload.get("currencyCode", "KES"),
            "status": payload.get("transactionStatus"),
            "reference": payload.get("merchantTransactionID"),
            "payer_phone": payload.get("msisdn"),
            "raw_payload": payload,
        }

    def fetch_transactions(self, start_date: str, end_date: str, cursor: Optional[str] = None) -> Tuple[list, Optional[str]]:
        return [], None  # Tingg API is request-per-status; rely on webhooks

    def fetch_settlement_batches(
        self, start_date: str, end_date: str, cursor: Optional[str] = None
    ) -> Tuple[list, Optional[str]]:
        return [], None

    def request_refund(self, original_provider_tx_id: str, amount: str, reason: str) -> Dict[str, Any]:
        payload = {
            "originalTransactionID": original_provider_tx_id,
            "serviceCode": self._service_code,
            "refundAmount": amount,
            "reason": reason,
        }
        signature = self._sign(payload)
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {self._api_key}", "signature": signature}
        resp = requests.post(f"{self._base_url}/paymentgateway/refund", json=payload, headers=headers, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        return {"status": data.get("status"), "refund_id": data.get("refundID"), "amount": amount}
