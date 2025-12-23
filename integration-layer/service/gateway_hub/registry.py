"""Registry for payment gateway adapters."""

from __future__ import annotations

from typing import Dict, Optional, Type

from gateway_hub.adapters.base import PaymentGatewayAdapter
from gateway_hub.adapters.paystack import PaystackAdapter
from gateway_hub.adapters.dpopay import DpoPayAdapter
from gateway_hub.adapters.pesapal_stub import PesapalAdapter
from gateway_hub.adapters.tingg_stub import TinggAdapterStub
from gateway_hub.adapters.interswitch_stub import InterswitchAdapterStub
from gateway_hub.adapters.kora_stub import KoraAdapterStub
from gateway_hub.adapters.mpesa_daraja_stub import MpesaDarajaAdapterStub


class GatewayAdapterRegistry:
    _registry: Dict[str, Type[PaymentGatewayAdapter]] = {
        PaystackAdapter.provider_code: PaystackAdapter,
        DpoPayAdapter.provider_code: DpoPayAdapter,
        PesapalAdapter.provider_code: PesapalAdapter,
        TinggAdapterStub.provider_code: TinggAdapterStub,
        InterswitchAdapterStub.provider_code: InterswitchAdapterStub,
        KoraAdapterStub.provider_code: KoraAdapterStub,
        MpesaDarajaAdapterStub.provider_code: MpesaDarajaAdapterStub,
    }

    @classmethod
    def register(cls, adapter_cls: Type[PaymentGatewayAdapter]) -> None:
        cls._registry[adapter_cls.provider_code] = adapter_cls

    @classmethod
    def get(cls, provider_code: str, secrets: Dict[str, str]) -> Optional[PaymentGatewayAdapter]:
        adapter_cls = cls._registry.get(provider_code)
        if not adapter_cls:
            return None
        return adapter_cls(secrets)
