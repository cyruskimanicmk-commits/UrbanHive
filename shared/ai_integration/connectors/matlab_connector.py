"""
MathWorks (MATLAB Copilot) connector.
"""
import logging
from typing import Dict, Any, List, Optional
import requests
from .base import BaseAIConnector

logger = logging.getLogger(__name__)


class MATLABCopilotConnector(BaseAIConnector):
    """Connector for MATLAB Copilot API."""
    
    def __init__(self, config: Dict[str, Any], user_id: Optional[str] = None):
        super().__init__(config, user_id)
        self.api_key = config.get('api_key')
        self.api_endpoint = config.get('api_endpoint', 'https://api.mathworks.com/copilot/v1')
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        })
    
    def get_required_config_fields(self) -> List[str]:
        return ['api_key']
    
    def get_available_models(self) -> List[str]:
        """Get list of available MATLAB Copilot models."""
        return [
            'matlab-copilot-pro',
            'matlab-copilot-standard',
        ]
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Send chat request to MATLAB Copilot."""
        try:
            model = model or self.config.get('default_model') or 'matlab-copilot-standard'
            temperature = temperature if temperature is not None else self.config.get('temperature', 0.7)
            max_tokens = max_tokens or self.config.get('max_tokens', 2000)
            
            # MATLAB Copilot API format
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
            logger.error(f"MATLAB Copilot API error: {str(e)}")
            raise
    
    def calculate_cost(self, usage: Dict[str, int], model: str) -> float:
        """Calculate cost based on MATLAB Copilot pricing."""
        # MATLAB Copilot pricing (approximate - actual pricing may vary)
        pricing = {
            'matlab-copilot-pro': {'prompt': 0.002, 'completion': 0.004},
            'matlab-copilot-standard': {'prompt': 0.001, 'completion': 0.002},
        }
        
        model_pricing = pricing.get(model, pricing['matlab-copilot-standard'])
        prompt_cost = (usage.get('prompt_tokens', 0) / 1000) * model_pricing['prompt']
        completion_cost = (usage.get('completion_tokens', 0) / 1000) * model_pricing['completion']
        
        return prompt_cost + completion_cost





