"""
OpenAI (ChatGPT) connector.
"""
import logging
from typing import Dict, Any, List, Optional
from openai import OpenAI
from .base import BaseAIConnector

logger = logging.getLogger(__name__)


class OpenAIConnector(BaseAIConnector):
    """Connector for OpenAI API (ChatGPT)."""
    
    def __init__(self, config: Dict[str, Any], user_id: Optional[str] = None):
        super().__init__(config, user_id)
        self.api_key = config.get('api_key')
        self.base_url = config.get('api_endpoint') or 'https://api.openai.com/v1'
        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)
    
    def get_required_config_fields(self) -> List[str]:
        return ['api_key']
    
    def get_available_models(self) -> List[str]:
        """Get list of available OpenAI models."""
        return [
            'gpt-4-turbo-preview',
            'gpt-4',
            'gpt-4-32k',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo-16k',
        ]
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Send chat request to OpenAI."""
        try:
            model = model or self.config.get('default_model') or 'gpt-3.5-turbo'
            temperature = temperature if temperature is not None else self.config.get('temperature', 0.7)
            max_tokens = max_tokens or self.config.get('max_tokens', 2000)
            citations = self.format_citations(kwargs.get("grounding_sources"))
            
            response = self.client.chat.completions.create(
                model=model,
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
            logger.error(f"OpenAI API error: {str(e)}")
            raise
    
    def calculate_cost(self, usage: Dict[str, int], model: str) -> float:
        """Calculate cost based on OpenAI pricing."""
        # Pricing as of 2024 (approximate)
        pricing = {
            'gpt-4-turbo-preview': {'prompt': 0.01, 'completion': 0.03},
            'gpt-4': {'prompt': 0.03, 'completion': 0.06},
            'gpt-4-32k': {'prompt': 0.06, 'completion': 0.12},
            'gpt-3.5-turbo': {'prompt': 0.0015, 'completion': 0.002},
            'gpt-3.5-turbo-16k': {'prompt': 0.003, 'completion': 0.004},
        }
        
        model_pricing = pricing.get(model, pricing['gpt-3.5-turbo'])
        prompt_cost = (usage.get('prompt_tokens', 0) / 1000) * model_pricing['prompt']
        completion_cost = (usage.get('completion_tokens', 0) / 1000) * model_pricing['completion']
        
        return prompt_cost + completion_cost





