"""
Base Adapter for Marketing Platform Connectors.

All platform connectors inherit from this base to ensure consistent
governance, health scoring, and audit logging.
"""
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

logger = logging.getLogger(__name__)


class PlatformType(str, Enum):
    """Supported marketing platforms."""
    META = "meta"
    GOOGLE = "google"
    LINKEDIN = "linkedin"
    TIKTOK = "tiktok"
    X = "x"


class ConnectionStatus(str, Enum):
    """Platform connection status."""
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    EXPIRED = "expired"
    ERROR = "error"
    RATE_LIMITED = "rate_limited"


@dataclass
class AdapterConfig:
    """Configuration for platform adapter."""
    platform: PlatformType
    account_id: str
    api_version: str
    timeout_seconds: int = 30
    retry_count: int = 3
    rate_limit_per_minute: int = 100


@dataclass
class AdapterHealth:
    """Health metrics for adapter."""
    status: ConnectionStatus
    last_success: Optional[datetime]
    last_error: Optional[datetime]
    error_count: int
    success_rate: float
    avg_latency_ms: float


class BaseMarketingAdapter(ABC):
    """
    Abstract base class for marketing platform adapters.
    
    Implements:
    - Token management (via vault reference)
    - Health scoring
    - Rate limiting
    - Audit logging
    - Common governance hooks
    """
    
    def __init__(self, config: AdapterConfig, token_vault_key: str):
        self.config = config
        self.token_vault_key = token_vault_key
        self._access_token: Optional[str] = None
        self._token_expires_at: Optional[datetime] = None
        self._health = AdapterHealth(
            status=ConnectionStatus.DISCONNECTED,
            last_success=None,
            last_error=None,
            error_count=0,
            success_rate=1.0,
            avg_latency_ms=0.0,
        )
    
    @abstractmethod
    def connect(self) -> bool:
        """Establish connection to platform."""
        pass
    
    @abstractmethod
    def disconnect(self) -> bool:
        """Disconnect from platform."""
        pass
    
    @abstractmethod
    def verify_token(self) -> bool:
        """Verify current access token is valid."""
        pass
    
    @abstractmethod
    def refresh_token(self) -> bool:
        """Refresh access token."""
        pass
    
    @abstractmethod
    def create_campaign(self, campaign_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a campaign on the platform."""
        pass
    
    @abstractmethod
    def update_campaign(self, campaign_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing campaign."""
        pass
    
    @abstractmethod
    def get_campaign(self, campaign_id: str) -> Dict[str, Any]:
        """Get campaign details from platform."""
        pass
    
    @abstractmethod
    def pause_campaign(self, campaign_id: str) -> bool:
        """Pause a campaign."""
        pass
    
    @abstractmethod
    def resume_campaign(self, campaign_id: str) -> bool:
        """Resume a paused campaign."""
        pass
    
    @abstractmethod
    def delete_campaign(self, campaign_id: str) -> bool:
        """Delete a campaign (takedown)."""
        pass
    
    @abstractmethod
    def get_insights(self, campaign_id: str, date_range: Dict[str, str]) -> Dict[str, Any]:
        """Get campaign insights/analytics."""
        pass
    
    @abstractmethod
    def send_conversion_event(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Send conversion event to platform."""
        pass
    
    def get_access_token(self) -> str:
        """Get access token from vault."""
        if self._access_token and self._token_expires_at:
            if datetime.utcnow() < self._token_expires_at:
                return self._access_token
        
        # Fetch from vault
        self._access_token = self._fetch_token_from_vault()
        return self._access_token
    
    def _fetch_token_from_vault(self) -> str:
        """Fetch token from secure vault."""
        # Integration with Azure Key Vault, AWS Secrets Manager, etc.
        from django.conf import settings
        
        # Stub: In production, use actual vault client
        vault_tokens = getattr(settings, 'PLATFORM_TOKENS', {})
        return vault_tokens.get(self.token_vault_key, '')
    
    def record_success(self, latency_ms: float):
        """Record successful API call."""
        self._health.last_success = datetime.utcnow()
        self._health.error_count = 0
        self._health.status = ConnectionStatus.CONNECTED
        
        # Rolling average latency
        if self._health.avg_latency_ms == 0:
            self._health.avg_latency_ms = latency_ms
        else:
            self._health.avg_latency_ms = (
                self._health.avg_latency_ms * 0.9 + latency_ms * 0.1
            )
        
        # Update success rate
        self._health.success_rate = min(1.0, self._health.success_rate * 0.95 + 0.05)
    
    def record_error(self, error: Exception):
        """Record API error."""
        self._health.last_error = datetime.utcnow()
        self._health.error_count += 1
        self._health.success_rate = max(0.0, self._health.success_rate * 0.95)
        
        if self._health.error_count >= 5:
            self._health.status = ConnectionStatus.ERROR
        
        logger.error(f"Adapter error for {self.config.platform}: {error}")
    
    def get_health(self) -> AdapterHealth:
        """Get current health metrics."""
        return self._health
    
    def is_healthy(self) -> bool:
        """Check if adapter is healthy."""
        return self._health.status == ConnectionStatus.CONNECTED


class LinkedInAdapter(BaseMarketingAdapter):
    """LinkedIn Marketing API adapter stub."""
    
    def __init__(self, account_id: str, token_vault_key: str):
        config = AdapterConfig(
            platform=PlatformType.LINKEDIN,
            account_id=account_id,
            api_version="v2",
            rate_limit_per_minute=60,
        )
        super().__init__(config, token_vault_key)
    
    def connect(self) -> bool:
        logger.info("LinkedIn adapter: connect() - stub")
        self._health.status = ConnectionStatus.CONNECTED
        return True
    
    def disconnect(self) -> bool:
        logger.info("LinkedIn adapter: disconnect() - stub")
        self._health.status = ConnectionStatus.DISCONNECTED
        return True
    
    def verify_token(self) -> bool:
        logger.info("LinkedIn adapter: verify_token() - stub")
        return True
    
    def refresh_token(self) -> bool:
        logger.info("LinkedIn adapter: refresh_token() - stub")
        return True
    
    def create_campaign(self, campaign_data: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("LinkedIn adapter: create_campaign() - stub")
        return {"id": "li_campaign_stub", "status": "created"}
    
    def update_campaign(self, campaign_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        logger.info(f"LinkedIn adapter: update_campaign({campaign_id}) - stub")
        return {"id": campaign_id, "status": "updated"}
    
    def get_campaign(self, campaign_id: str) -> Dict[str, Any]:
        logger.info(f"LinkedIn adapter: get_campaign({campaign_id}) - stub")
        return {"id": campaign_id}
    
    def pause_campaign(self, campaign_id: str) -> bool:
        logger.info(f"LinkedIn adapter: pause_campaign({campaign_id}) - stub")
        return True
    
    def resume_campaign(self, campaign_id: str) -> bool:
        logger.info(f"LinkedIn adapter: resume_campaign({campaign_id}) - stub")
        return True
    
    def delete_campaign(self, campaign_id: str) -> bool:
        logger.info(f"LinkedIn adapter: delete_campaign({campaign_id}) - stub")
        return True
    
    def get_insights(self, campaign_id: str, date_range: Dict[str, str]) -> Dict[str, Any]:
        logger.info(f"LinkedIn adapter: get_insights({campaign_id}) - stub")
        return {"impressions": 0, "clicks": 0, "spend": 0}
    
    def send_conversion_event(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("LinkedIn adapter: send_conversion_event() - stub")
        return {"status": "stub"}


class TikTokAdapter(BaseMarketingAdapter):
    """TikTok Marketing API adapter stub."""
    
    def __init__(self, account_id: str, token_vault_key: str):
        config = AdapterConfig(
            platform=PlatformType.TIKTOK,
            account_id=account_id,
            api_version="v1.3",
            rate_limit_per_minute=50,
        )
        super().__init__(config, token_vault_key)
    
    def connect(self) -> bool:
        logger.info("TikTok adapter: connect() - stub")
        self._health.status = ConnectionStatus.CONNECTED
        return True
    
    def disconnect(self) -> bool:
        logger.info("TikTok adapter: disconnect() - stub")
        self._health.status = ConnectionStatus.DISCONNECTED
        return True
    
    def verify_token(self) -> bool:
        logger.info("TikTok adapter: verify_token() - stub")
        return True
    
    def refresh_token(self) -> bool:
        logger.info("TikTok adapter: refresh_token() - stub")
        return True
    
    def create_campaign(self, campaign_data: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("TikTok adapter: create_campaign() - stub")
        return {"id": "tt_campaign_stub", "status": "created"}
    
    def update_campaign(self, campaign_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        logger.info(f"TikTok adapter: update_campaign({campaign_id}) - stub")
        return {"id": campaign_id, "status": "updated"}
    
    def get_campaign(self, campaign_id: str) -> Dict[str, Any]:
        logger.info(f"TikTok adapter: get_campaign({campaign_id}) - stub")
        return {"id": campaign_id}
    
    def pause_campaign(self, campaign_id: str) -> bool:
        logger.info(f"TikTok adapter: pause_campaign({campaign_id}) - stub")
        return True
    
    def resume_campaign(self, campaign_id: str) -> bool:
        logger.info(f"TikTok adapter: resume_campaign({campaign_id}) - stub")
        return True
    
    def delete_campaign(self, campaign_id: str) -> bool:
        logger.info(f"TikTok adapter: delete_campaign({campaign_id}) - stub")
        return True
    
    def get_insights(self, campaign_id: str, date_range: Dict[str, str]) -> Dict[str, Any]:
        logger.info(f"TikTok adapter: get_insights({campaign_id}) - stub")
        return {"impressions": 0, "clicks": 0, "spend": 0}
    
    def send_conversion_event(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("TikTok adapter: send_conversion_event() - stub")
        return {"status": "stub"}


class XAdapter(BaseMarketingAdapter):
    """X (Twitter) Marketing API adapter stub."""
    
    def __init__(self, account_id: str, token_vault_key: str):
        config = AdapterConfig(
            platform=PlatformType.X,
            account_id=account_id,
            api_version="v2",
            rate_limit_per_minute=30,
        )
        super().__init__(config, token_vault_key)
    
    def connect(self) -> bool:
        logger.info("X adapter: connect() - stub")
        self._health.status = ConnectionStatus.CONNECTED
        return True
    
    def disconnect(self) -> bool:
        logger.info("X adapter: disconnect() - stub")
        self._health.status = ConnectionStatus.DISCONNECTED
        return True
    
    def verify_token(self) -> bool:
        logger.info("X adapter: verify_token() - stub")
        return True
    
    def refresh_token(self) -> bool:
        logger.info("X adapter: refresh_token() - stub")
        return True
    
    def create_campaign(self, campaign_data: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("X adapter: create_campaign() - stub")
        return {"id": "x_campaign_stub", "status": "created"}
    
    def update_campaign(self, campaign_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        logger.info(f"X adapter: update_campaign({campaign_id}) - stub")
        return {"id": campaign_id, "status": "updated"}
    
    def get_campaign(self, campaign_id: str) -> Dict[str, Any]:
        logger.info(f"X adapter: get_campaign({campaign_id}) - stub")
        return {"id": campaign_id}
    
    def pause_campaign(self, campaign_id: str) -> bool:
        logger.info(f"X adapter: pause_campaign({campaign_id}) - stub")
        return True
    
    def resume_campaign(self, campaign_id: str) -> bool:
        logger.info(f"X adapter: resume_campaign({campaign_id}) - stub")
        return True
    
    def delete_campaign(self, campaign_id: str) -> bool:
        logger.info(f"X adapter: delete_campaign({campaign_id}) - stub")
        return True
    
    def get_insights(self, campaign_id: str, date_range: Dict[str, str]) -> Dict[str, Any]:
        logger.info(f"X adapter: get_insights({campaign_id}) - stub")
        return {"impressions": 0, "clicks": 0, "spend": 0}
    
    def send_conversion_event(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("X adapter: send_conversion_event() - stub")
        return {"status": "stub"}









