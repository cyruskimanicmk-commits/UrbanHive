# Integration Layer - Payment Gateway Adapters
# Kenya Land Real Estate Platform - Payments and Reconciliation Capability

"""
Payment gateway adapter registry and base classes.

Adapters:
- MpesaDarajaAdapter: Safaricom M-Pesa integration
- KenyaBankStatementAdapter: Bank statement imports
- PaystackAdapter: Paystack payment gateway (stub)
- DPOAdapter: DPO Pay integration (stub)
"""

from .base import (
    PaymentGatewayAdapter,
    StatementImportAdapter,
    AdapterConfig,
    PaymentIntent,
    WebhookValidation,
    NormalizedTransaction,
    SettlementBatch,
)

from .mpesa_daraja import MpesaDarajaAdapter, MpesaConfig
from .bank_statement import KenyaBankStatementAdapter, create_bank_adapter

__all__ = [
    # Base classes
    'PaymentGatewayAdapter',
    'StatementImportAdapter',
    'AdapterConfig',
    'PaymentIntent',
    'WebhookValidation',
    'NormalizedTransaction',
    'SettlementBatch',
    # Adapters
    'MpesaDarajaAdapter',
    'MpesaConfig',
    'KenyaBankStatementAdapter',
    'create_bank_adapter',
]


# Adapter registry
ADAPTER_REGISTRY = {
    'mpesa': MpesaDarajaAdapter,
    'mpesa_paybill': MpesaDarajaAdapter,
    'mpesa_till': MpesaDarajaAdapter,
    'bank_import': KenyaBankStatementAdapter,
    # Stubs for future implementation
    'paystack': None,
    'dpo': None,
    'pesapal': None,
    'tingg': None,
    'interswitch': None,
    'flutterwave': None,
}


def get_adapter(provider_code: str):
    """Get adapter class for a provider code."""
    adapter_class = ADAPTER_REGISTRY.get(provider_code)
    if adapter_class is None:
        raise ValueError(f"No adapter registered for provider: {provider_code}")
    return adapter_class









