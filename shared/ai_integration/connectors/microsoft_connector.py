"""
Microsoft (Copilot) connector.
"""
import logging
from typing import Dict, Any, List, Optional
from openai import AzureOpenAI
from .base import BaseAIConnector

logger = logging.getLogger(__name__)


class MicrosoftCopilotConnector(BaseAIConnector):
    """Connector for Microsoft Copilot (Azure OpenAI)."""
    
    def __init__(self, config: Dict[str, Any], user_id: Optional[str] = None):
        super().__init__(config, user_id)
        self.api_key = config.get('api_key')
        self.api_endpoint = config.get('api_endpoint')
        self.api_version = config.get('api_version', '2024-02-15-preview')
        self.deployment_name = config.get('deployment_name', 'gpt-4')
        
        if not self.api_endpoint:
            raise ValueError("Microsoft Copilot requires api_endpoint (Azure OpenAI endpoint)")
        
        self.client = AzureOpenAI(
            api_key=self.api_key,
            api_version=self.api_version,
            azure_endpoint=self.api_endpoint
        )
    
    def get_required_config_fields(self) -> List[str]:
        return ['api_key', 'api_endpoint']
    
    def get_available_models(self) -> List[str]:
        """Get list of available Azure OpenAI models."""
        # These are deployment names, not model names
        return [
            'gpt-4',
            'gpt-4-turbo',
            'gpt-35-turbo',
            'gpt-35-turbo-16k',
        ]
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Send chat request to Azure OpenAI."""
        try:
            deployment = model or self.deployment_name
            temperature = temperature if temperature is not None else self.config.get('temperature', 0.7)
            max_tokens = max_tokens or self.config.get('max_tokens', 2000)
            citations = self.format_citations(kwargs.get("grounding_sources"))
            
            response = self.client.chat.completions.create(
                model=deployment,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            
            return {
                'content': response.choices[0].message.content,
                'usage': {
                    'prompt_tokens': response.usage.prompt_tokens,
                    'completion_tokens': response.usage.completion_tokens,
                    'total_tokens': response.usage.total_tokens,
                },
                'model': response.model,
                'finish_reason': response.choices[0].finish_reason,
                'citations': citations,
            }
        except Exception as e:
            logger.error(f"Microsoft Copilot API error: {str(e)}")
            raise
    
    def calculate_cost(self, usage: Dict[str, int], model: str) -> float:
        """Calculate cost based on Azure OpenAI pricing."""
        # Azure OpenAI pricing is similar to OpenAI but may vary
        # This is approximate - actual pricing depends on Azure subscription
        pricing = {
            'gpt-4': {'prompt': 0.03, 'completion': 0.06},
            'gpt-4-turbo': {'prompt': 0.01, 'completion': 0.03},
            'gpt-35-turbo': {'prompt': 0.0015, 'completion': 0.002},
            'gpt-35-turbo-16k': {'prompt': 0.003, 'completion': 0.004},
        }
        
        model_pricing = pricing.get(model, pricing['gpt-35-turbo'])
        prompt_cost = (usage.get('prompt_tokens', 0) / 1000) * model_pricing['prompt']
        completion_cost = (usage.get('completion_tokens', 0) / 1000) * model_pricing['completion']
        
        return prompt_cost + completion_cost





