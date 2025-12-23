"""Registry for payment/banking connectors."""

from typing import Dict, Type, Optional
from connectors.payments_base import PaymentConnectorBase
from connectors.flutterwave import FlutterwaveConnector
from connectors.bank_generic import GenericBankConnector


class PaymentsConnectorRegistry:
    _registry: Dict[str, Type[PaymentConnectorBase]] = {
        FlutterwaveConnector.connector_code: FlutterwaveConnector,
        GenericBankConnector.connector_code: GenericBankConnector,
    }

    @classmethod
    def get(cls, code: str, signing_secret: str) -> Optional[PaymentConnectorBase]:
        connector_cls = cls._registry.get(code)
        if not connector_cls:
            return None
        return connector_cls(signing_secret)
