"""
Marketing Platform Adapters.

Provides unified interface for multiple advertising platforms
with consistent governance, health scoring, and audit logging.
"""

from connectors.adapters.base_adapter import (
    PlatformType,
    ConnectionStatus,
    AdapterConfig,
    AdapterHealth,
    BaseMarketingAdapter,
    LinkedInAdapter,
    TikTokAdapter,
    XAdapter,
)

__all__ = [
    "PlatformType",
    "ConnectionStatus",
    "AdapterConfig",
    "AdapterHealth",
    "BaseMarketingAdapter",
    "LinkedInAdapter",
    "TikTokAdapter",
    "XAdapter",
]









