"""
Albert AI connector for real estate specific AI.
"""
import logging
from typing import Dict, Any, List, Optional
import requests
from .base import BaseAIConnector

logger = logging.getLogger(__name__)


class AlbertAIConnector(BaseAIConnector):
    """Connector for Albert AI (real estate specific)."""
    
    def __init__(self, config: Dict[str, Any], user_id: Optional[str] = None):
        super().__init__(config, user_id)
        self.api_key = config.get('api_key')
        self.api_endpoint = config.get('api_endpoint', 'https://api.albert.ai/v1')
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        })
    
    def get_required_config_fields(self) -> List[str]:
        return ['api_key']
    
    def get_available_models(self) -> List[str]:
        """Get list of available Albert AI models."""
        return [
            'albert-property-analyst',
            'albert-market-insights',
            'albert-lead-qualifier',
        ]
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Send chat request to Albert AI."""
        try:
            model = model or self.config.get('default_model') or 'albert-property-analyst'
            temperature = temperature if temperature is not None else self.config.get('temperature', 0.7)
            max_tokens = max_tokens or self.config.get('max_tokens', 2000)
            
            # Albert AI API format
            payload = {
                'model': model,
                'messages': messages,
                'temperature': temperature,
                'max_tokens': max_tokens,
                **kwargs
            }
            
            response = self.session.post(
                f'{self.api_endpoint}/chat/completions',
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            data = response.json()
            
            return {
                'content': data['choices'][0]['message']['content'],
                'usage': {
                    'prompt_tokens': data['usage']['prompt_tokens'],
                    'completion_tokens': data['usage']['completion_tokens'],
                    'total_tokens': data['usage']['total_tokens'],
                },
                'model': data['model'],
                'finish_reason': data['choices'][0]['finish_reason'],
            }
        except Exception as e:
            logger.error(f"Albert AI API error: {str(e)}")
            raise
    
    def analyze_property(self, property_data: Dict[str, Any]) -> Dict[str, Any]:
        """Real estate specific: Analyze property data."""
        messages = [
            {
                'role': 'system',
                'content': 'You are a real estate analyst. Analyze property data and provide insights.'
            },
            {
                'role': 'user',
                'content': f"Analyze this property: {property_data}"
            }
        ]
        return self.chat(messages, model='albert-property-analyst')
    
    def qualify_lead(self, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """Real estate specific: Qualify lead."""
        messages = [
            {
                'role': 'system',
                'content': 'You are a real estate lead qualification expert. Analyze leads and provide qualification scores.'
            },
            {
                'role': 'user',
                'content': f"Qualify this lead: {lead_data}"
            }
        ]
        return self.chat(messages, model='albert-lead-qualifier')
    
    def calculate_cost(self, usage: Dict[str, int], model: str) -> float:
        """Calculate cost based on Albert AI pricing."""
        # Albert AI pricing (approximate - actual pricing may vary)
        pricing = {
            'albert-property-analyst': {'prompt': 0.003, 'completion': 0.006},
            'albert-market-insights': {'prompt': 0.002, 'completion': 0.004},
            'albert-lead-qualifier': {'prompt': 0.001, 'completion': 0.002},
        }
        
        model_pricing = pricing.get(model, pricing['albert-property-analyst'])
        prompt_cost = (usage.get('prompt_tokens', 0) / 1000) * model_pricing['prompt']
        completion_cost = (usage.get('completion_tokens', 0) / 1000) * model_pricing['completion']
        
        return prompt_cost + completion_cost





