"""DPO Pay adapter implementation (collections + settlements)."""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any, Dict, Optional, Tuple

import requests

from integration_layer.service.gateway_hub.adapters.base import PaymentGatewayAdapter


class DpoPayAdapter(PaymentGatewayAdapter):
    provider_code = "dpopay"
    supports_refunds = True
    connector_version = "v1"

    @property
    def _merchant_token(self) -> str:
        return self.secrets.get("merchant_token", "")

    @property
    def _company_token(self) -> str:
        return self.secrets.get("company_token", "")

    @property
    def _base_url(self) -> str:
        return self.secrets.get("base_url", "https://secure.3gdirectpay.com")

    def _headers(self) -> Dict[str, str]:
        return {"Content-Type": "application/json"}

    def _sign(self, payload: Dict[str, Any]) -> str:
        secret = self.secrets.get("webhook_secret", "")
        return hmac.new(secret.encode("utf-8"), json.dumps(payload, separators=(",", ":")).encode("utf-8"), hashlib.sha256).hexdigest()

    def create_payment_request(
        self, amount: str, currency: str, customer_reference: str, schedule_line_ref: str, metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        payload = {
            "CompanyToken": self._company_token,
            "Request": "createToken",
            "Transaction": {
                "PaymentAmount": amount,
                "PaymentCurrency": currency,
                "CompanyRef": schedule_line_ref,
                "RedirectURL": metadata.get("redirect_url"),
                "BackURL": metadata.get("cancel_url"),
                "CustomerPhone": metadata.get("customer_phone"),
                "CustomerEmail": metadata.get("customer_email"),
            },
        }
        resp = requests.post(f"{self._base_url}/API/v6/", headers=self._headers(), json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json().get("Transaction", {})
        return {
            "provider_payment_id": data.get("TransToken"),
            "payment_url": f"{self._base_url}/payment/redirect/{data.get('TransToken')}",
        }

    def verify_payment_status(self, provider_payment_id: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        payload = {"CompanyToken": self._company_token, "Request": "verifyToken", "Transaction": {"TransToken": provider_payment_id}}
        resp = requests.post(f"{self._base_url}/API/v6/", headers=self._headers(), json=payload, timeout=30)
        resp.raise_for_status()
        tx = resp.json().get("Transaction", {})
        status = tx.get("Status")
        return {
            "provider_tx_id": tx.get("TransactionID"),
            "provider_payment_id": provider_payment_id,
            "status": status,
            "amount": tx.get("PaymentAmount"),
            "currency": tx.get("PaymentCurrency", "KES"),
            "reference": tx.get("CompanyRef"),
        }

    def validate_webhook(self, headers: Dict[str, str], body: bytes) -> bool:
        signature = headers.get("X-DPO-Signature", "")
        secret = self.secrets.get("webhook_secret", "")
        if not signature or not secret:
            return False
        computed = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(signature, computed)

    def parse_webhook(self, headers: Dict[str, str], body: bytes) -> Dict[str, Any]:
        payload = json.loads(body.decode("utf-8"))
        tx = payload.get("Transaction", {})
        amount = tx.get("PaymentAmount", "0")
        fee_amount = tx.get("FeeAmount", "0")
        return {
            "provider_code": self.provider_code,
            "event": payload.get("Event", "payment.update"),
            "provider_tx_id": tx.get("TransactionID"),
            "amount": amount,
            "fee_amount": fee_amount,
            "net_amount": str(float(amount) - float(fee_amount)),
            "currency": tx.get("PaymentCurrency", "KES"),
            "status": tx.get("Status"),
            "reference": tx.get("CompanyRef"),
            "payer_phone": tx.get("CustomerPhone"),
            "raw_payload": payload,
        }

    def fetch_transactions(self, start_date: str, end_date: str, cursor: Optional[str] = None) -> Tuple[list, Optional[str]]:
        payload = {
            "CompanyToken": self._company_token,
            "Request": "getTransactions",
            "StartDate": start_date,
            "EndDate": end_date,
            "Page": cursor or 1,
        }
        resp = requests.post(f"{self._base_url}/API/v6/", headers=self._headers(), json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json().get("Transactions", [])
        next_cursor = str(int(cursor or 1) + 1) if data else None
        normalized = [
            {
                "provider_tx_id": str(item.get("TransactionID")),
                "amount": item.get("PaymentAmount"),
                "currency": item.get("PaymentCurrency", "KES"),
                "status": item.get("Status"),
                "reference": item.get("CompanyRef"),
                "occurred_at": item.get("TransactionDate"),
                "raw_payload": item,
            }
            for item in data
        ]
        return normalized, next_cursor

    def fetch_settlement_batches(
        self, start_date: str, end_date: str, cursor: Optional[str] = None
    ) -> Tuple[list, Optional[str]]:
        payload = {
            "CompanyToken": self._company_token,
            "Request": "getSettlements",
            "StartDate": start_date,
            "EndDate": end_date,
            "Page": cursor or 1,
        }
        resp = requests.post(f"{self._base_url}/API/v6/", headers=self._headers(), json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json().get("Settlements", [])
        next_cursor = str(int(cursor or 1) + 1) if data else None
        normalized = [
            {
                "settlement_batch_id": item.get("SettlementID"),
                "period_start": item.get("PeriodStart"),
                "period_end": item.get("PeriodEnd"),
                "currency": item.get("Currency", "KES"),
                "total_gross": item.get("GrossAmount"),
                "total_fees": item.get("Fees"),
                "total_net": item.get("NetAmount"),
                "raw_payload": item,
            }
            for item in data
        ]
        return normalized, next_cursor

    def request_refund(self, original_provider_tx_id: str, amount: str, reason: str) -> Dict[str, Any]:
        payload = {
            "CompanyToken": self._company_token,
            "Request": "refundTransaction",
            "Transaction": {"TransactionID": original_provider_tx_id, "RefundAmount": amount, "Reason": reason},
        }
        resp = requests.post(f"{self._base_url}/API/v6/", headers=self._headers(), json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json().get("Transaction", {})
        return {"refund_id": data.get("RefundID"), "status": data.get("Status"), "amount": amount}
