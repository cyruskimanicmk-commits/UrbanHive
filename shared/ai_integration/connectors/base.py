"""
Base class for AI connectors.
"""
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class BaseAIConnector(ABC):
    """Abstract base class for all AI connectors."""
    
    def __init__(self, config: Dict[str, Any], user_id: Optional[str] = None):
        """
        Initialize AI connector.
        
        Args:
            config: Configuration dictionary with API keys, endpoints, etc.
            user_id: Optional user ID for user-specific operations
        """
        self.config = config
        self.user_id = user_id
        self.provider_name = self.__class__.__name__
    
    @abstractmethod
    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send chat messages to AI and get response.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model name (optional, uses default if not provided)
            temperature: Temperature parameter (0.0-2.0)
            max_tokens: Maximum tokens in response
            **kwargs: Additional provider-specific parameters
        
        Returns:
            Dict with:
                - content: Response text
                - usage: Token usage info
                - model: Model used
                - finish_reason: Reason for completion
        """
        pass
    
    @abstractmethod
    def get_available_models(self) -> List[str]:
        """Get list of available models for this provider."""
        pass
    
    def validate_config(self) -> bool:
        """Validate connector configuration."""
        required_fields = self.get_required_config_fields()
        for field in required_fields:
            if field not in self.config or not self.config[field]:
                logger.error(f"Missing required config field: {field}")
                return False
        return True
    
    @abstractmethod
    def get_required_config_fields(self) -> List[str]:
        """Get list of required configuration fields."""
        pass
    
    def calculate_cost(self, usage: Dict[str, int], model: str) -> float:
        """
        Calculate cost based on token usage.
        
        Args:
            usage: Dict with prompt_tokens, completion_tokens, total_tokens
            model: Model name
        
        Returns:
            Cost in USD
        """
        # Default implementation - should be overridden by subclasses
        return 0.0
    
    def format_messages(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        Format messages for provider-specific format.
        
        Args:
            messages: List of message dicts
        
        Returns:
            Formatted messages
        """
        # Default implementation - most providers use standard format
        return messages
    
    def format_citations(self, sources: Optional[List[str]]) -> List[Dict[str, str]]:
        """
        Minimal retrieval stub: turn grounding source identifiers into citation records.
        
        Args:
            sources: List of source identifiers/URIs
        Returns:
            List of citation dicts
        """
        if not sources:
            return []
        return [{"source": src, "confidence": 1.0} for src in sources]
    
    def __repr__(self):
        return f"<{self.provider_name}Connector(user_id={self.user_id})>"





