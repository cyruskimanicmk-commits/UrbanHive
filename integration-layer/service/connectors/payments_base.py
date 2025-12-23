"""Base classes for payment/banking connectors."""

import abc
from typing import Dict, Any, Optional, Tuple


class PaymentConnectorBase(abc.ABC):
    """Abstract connector for collections/payouts and statements."""

    connector_code: str = "BASE"

    @abc.abstractmethod
    def verify_webhook(self, headers: Dict[str, str], body: bytes) -> bool:
        """Return True if signature/timestamp is valid."""

    @abc.abstractmethod
    def normalize_webhook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize provider webhook into ExternalTransaction payload."""

    @abc.abstractmethod
    def create_payment_intent(self, amount: str, currency: str, customer_reference: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Create provider-side intent and return ids/links."""

    @abc.abstractmethod
    def initiate_payout(self, amount: str, currency: str, destination: Dict[str, Any], metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Trigger payout/transfer."""

    @abc.abstractmethod
    def pull_statements(self, account: Dict[str, Any], start_date: str, end_date: str) -> Tuple[list, Optional[str]]:
        """Return list of normalized statement lines and optional next cursor."""


class SignatureError(Exception):
    """Raised when signature validation fails."""
