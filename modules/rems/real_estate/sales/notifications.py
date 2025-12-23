import os
from typing import Optional
from django.conf import settings

try:
    from twilio.rest import Client  # type: ignore
except Exception:  # Twilio optional
    Client = None  # noqa


def send_sms(to_phone: str, message: str) -> Optional[str]:
    """Send SMS using Twilio if configured. Returns SID or None."""
    account = os.getenv("TWILIO_ACCOUNT_SID")
    token = os.getenv("TWILIO_AUTH_TOKEN")
    sender = os.getenv("TWILIO_FROM_NUMBER")
    if not all([Client, account, token, sender]):
        return None
    client = Client(account, token)
    msg = client.messages.create(body=message, from_=sender, to=to_phone)
    return msg.sid


