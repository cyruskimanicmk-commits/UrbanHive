"""M-Pesa Daraja adapter (push prompt + status + webhook validation)."""

from __future__ import annotations

import base64
import datetime as dt
import hashlib
import hmac
import json
from typing import Any, Dict, Optional, Tuple

from integration_layer.service.gateway_hub.adapters.base import PaymentGatewayAdapter
import requests


class MpesaDarajaAdapterStub(PaymentGatewayAdapter):
    provider_code = "mpesa_daraja"
    supports_refunds = False
    supports_push_prompt = True
    connector_version = "v1"

    @property
    def _consumer_key(self) -> str:
        return self.secrets.get("consumer_key", "")

    @property
    def _consumer_secret(self) -> str:
        return self.secrets.get("consumer_secret", "")

    @property
    def _shortcode(self) -> str:
        return self.secrets.get("shortcode", "")

    @property
    def _passkey(self) -> str:
        return self.secrets.get("passkey", "")

    @property
    def _callback_url(self) -> str:
        return self.secrets.get("callback_url", "")

    @property
    def _webhook_secret(self) -> str:
        return self.secrets.get("webhook_secret", "")

    @property
    def _base_url(self) -> str:
        return self.secrets.get("base_url", "https://sandbox.safaricom.co.ke")

    def _auth_header(self) -> Dict[str, str]:
        resp = requests.get(
            f"{self._base_url}/oauth/v1/generate?grant_type=client_credentials",
            auth=(self._consumer_key, self._consumer_secret),
            timeout=20,
        )
        resp.raise_for_status()
        access_token = resp.json()["access_token"]
        return {"Authorization": f"Bearer {access_token}"}

    def _password(self, timestamp: str) -> str:
        data = f"{self._shortcode}{self._passkey}{timestamp}".encode()
        return base64.b64encode(data).decode()

    def create_payment_request(
        self, amount: str, currency: str, customer_reference: str, schedule_line_ref: str, metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        # For Daraja we initiate push prompt; this call returns intention
        return {"provider_payment_id": f"mpesa_{schedule_line_ref}", "note": "Use initiate_push_prompt"}

    def initiate_push_prompt(
        self, amount: str, currency: str, phone: str, schedule_line_ref: str, metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        timestamp = dt.datetime.now().strftime("%Y%m%d%H%M%S")
        payload = {
            "BusinessShortCode": self._shortcode,
            "Password": self._password(timestamp),
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": int(float(amount)),
            "PartyA": phone,
            "PartyB": self._shortcode,
            "PhoneNumber": phone,
            "CallBackURL": self._callback_url,
            "AccountReference": schedule_line_ref[:12],
            "TransactionDesc": metadata.get("description", "Land Payment")[:20],
        }
        headers = {"Content-Type": "application/json", **self._auth_header()}
        resp = requests.post(f"{self._base_url}/mpesa/stkpush/v1/processrequest", json=payload, headers=headers, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        return {
            "status": "initiated",
            "checkout_request_id": data.get("CheckoutRequestID"),
            "merchant_request_id": data.get("MerchantRequestID"),
            "raw": data,
        }

    def verify_payment_status(self, provider_payment_id: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        headers = self._auth_header()
        resp = requests.post(
            f"{self._base_url}/mpesa/stkpushquery/v1/query",
            json={
                "BusinessShortCode": self._shortcode,
                "Password": self._password(dt.datetime.now().strftime("%Y%m%d%H%M%S")),
                "Timestamp": dt.datetime.now().strftime("%Y%m%d%H%M%S"),
                "CheckoutRequestID": provider_payment_id,
            },
            headers=headers,
            timeout=20,
        )
        resp.raise_for_status()
        data = resp.json()
        result_code = str(data.get("ResultCode"))
        status = "success" if result_code == "0" else "pending"
        return {
            "provider_tx_id": provider_payment_id,
            "status": status,
            "amount": metadata.get("amount", "0"),
            "reference": metadata.get("schedule_line_ref"),
            "raw_payload": data,
        }

    def validate_webhook(self, headers: Dict[str, str], body: bytes) -> bool:
        if not self._webhook_secret:
            return False
        signature = headers.get("X-Mpesa-Signature", "") or headers.get("X-Safaricom-Signature", "")
        if not signature:
            return False
        computed = hmac.new(self._webhook_secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(signature, computed)

    def parse_webhook(self, headers: Dict[str, str], body: bytes) -> Dict[str, Any]:
        payload = json.loads(body.decode("utf-8"))
        body_obj = payload.get("Body", {})
        stk = body_obj.get("stkCallback", {})
        result_code = stk.get("ResultCode")
        items = {item.get("Name"): item.get("Value") for item in stk.get("CallbackMetadata", {}).get("Item", [])} if result_code == 0 else {}
        amount = items.get("Amount", 0)
        return {
            "provider_code": self.provider_code,
            "event": "payment.update",
            "provider_tx_id": stk.get("CheckoutRequestID"),
            "amount": str(amount),
            "fee_amount": "0",
            "net_amount": str(amount),
            "currency": "KES",
            "status": "success" if result_code == 0 else "failed",
            "reference": items.get("MpesaReceiptNumber"),
            "payer_phone": items.get("PhoneNumber"),
            "raw_payload": payload,
        }

    def fetch_transactions(self, start_date: str, end_date: str, cursor: Optional[str] = None) -> Tuple[list, Optional[str]]:
        return [], None

    def fetch_settlement_batches(
        self, start_date: str, end_date: str, cursor: Optional[str] = None
    ) -> Tuple[list, Optional[str]]:
        return [], None
