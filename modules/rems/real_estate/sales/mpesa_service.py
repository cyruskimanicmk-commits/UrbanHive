import base64
import datetime as dt
import requests
from dataclasses import dataclass
from typing import Optional, Dict, Any
from django.conf import settings
from marketing_site.utils import verify_hmac_signature


@dataclass
class MpesaConfig:
    base_url: str
    consumer_key: str
    consumer_secret: str
    shortcode: str
    passkey: str
    callback_url: str


def get_config() -> MpesaConfig:
    return MpesaConfig(
        base_url=getattr(settings, "MPESA_BASE_URL", "https://sandbox.safaricom.co.ke"),
        consumer_key=getattr(settings, "MPESA_CONSUMER_KEY", ""),
        consumer_secret=getattr(settings, "MPESA_CONSUMER_SECRET", ""),
        shortcode=getattr(settings, "MPESA_SHORTCODE", ""),
        passkey=getattr(settings, "MPESA_PASSKEY", ""),
        callback_url=getattr(settings, "MPESA_CALLBACK_URL", ""),
    )


def _auth_header(cfg: MpesaConfig) -> Dict[str, str]:
    resp = requests.get(
        f"{cfg.base_url}/oauth/v1/generate?grant_type=client_credentials",
        auth=(cfg.consumer_key, cfg.consumer_secret),
        timeout=20,
    )
    resp.raise_for_status()
    access_token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {access_token}"}


def _password(shortcode: str, passkey: str, timestamp: str) -> str:
    data = f"{shortcode}{passkey}{timestamp}".encode()
    return base64.b64encode(data).decode()


def initiate_stk_push(account_reference: str, amount_kes: int, phone: str, description: str = "Parcel Booking") -> Dict[str, Any]:
    cfg = get_config()
    timestamp = dt.datetime.now().strftime("%Y%m%d%H%M%S")
    payload = {
        "BusinessShortCode": cfg.shortcode,
        "Password": _password(cfg.shortcode, cfg.passkey, timestamp),
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": amount_kes,
        "PartyA": phone,
        "PartyB": cfg.shortcode,
        "PhoneNumber": phone,
        "CallBackURL": cfg.callback_url,
        "AccountReference": account_reference[:12],
        "TransactionDesc": description[:20],
    }
    headers = {"Content-Type": "application/json", **_auth_header(cfg)}
    resp = requests.post(f"{cfg.base_url}/mpesa/stkpush/v1/processrequest", json=payload, headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.json()


def verify_callback_signature(raw_body: bytes, signature_header: str) -> bool:
    """
    Verify M-Pesa callback signature using shared secret.

    Production callbacks should be validated against the Safaricom-provided
    signature. We use HMAC-SHA256 with MPESA_WEBHOOK_SECRET for compatibility
    with common gateway adapters. If not configured, we fail closed.
    """
    secret = getattr(settings, "MPESA_WEBHOOK_SECRET", "")
    if not secret:
        return False
    return verify_hmac_signature(secret, raw_body, signature_header or "")


def parse_stk_callback(data: Dict[str, Any]) -> Dict[str, Optional[str]]:
    body = data.get("Body", {})
    stk = body.get("stkCallback", {})
    result_code = stk.get("ResultCode")
    items = {item.get("Name"): item.get("Value") for item in stk.get("CallbackMetadata", {}).get("Item", [])} if result_code == 0 else {}
    return {
        "result_code": str(result_code) if result_code is not None else None,
        "result_desc": stk.get("ResultDesc"),
        "merchant_request_id": stk.get("MerchantRequestID"),
        "checkout_request_id": stk.get("CheckoutRequestID"),
        "amount": str(items.get("Amount")) if items.get("Amount") is not None else None,
        "mpesa_receipt": items.get("MpesaReceiptNumber"),
        "phone": str(items.get("PhoneNumber")) if items.get("PhoneNumber") is not None else None,
        "txn_date": str(items.get("TransactionDate")) if items.get("TransactionDate") is not None else None,
        "balance": str(items.get("Balance")) if items.get("Balance") is not None else None,
    }


