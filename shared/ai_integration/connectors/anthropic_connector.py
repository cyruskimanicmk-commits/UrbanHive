"""
Anthropic (Claude) connector.
"""
import logging
from typing import Dict, Any, List, Optional
from anthropic import Anthropic
from .base import BaseAIConnector

logger = logging.getLogger(__name__)


class AnthropicConnector(BaseAIConnector):
    """Connector for Anthropic API (Claude)."""
    
    def __init__(self, config: Dict[str, Any], user_id: Optional[str] = None):
        super().__init__(config, user_id)
        self.api_key = config.get('api_key')
        self.client = Anthropic(api_key=self.api_key)
    
    def get_required_config_fields(self) -> List[str]:
        return ['api_key']
    
    def get_available_models(self) -> List[str]:
        """Get list of available Claude models."""
        return [
            'claude-3-opus-20240229',
            'claude-3-sonnet-20240229',
            'claude-3-haiku-20240307',
            'claude-2.1',
            'claude-2.0',
        ]
    
    def format_messages(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """Format messages for Claude API."""
        # Claude uses 'user' and 'assistant' roles
        formatted = []
        for msg in messages:
            role = msg['role']
            if role == 'system':
                # Claude doesn't support system messages directly
                # We'll prepend it to the first user message
                continue
            formatted.append({
                'role': role if role in ['user', 'assistant'] else 'user',
                'content': msg['content']
            })
        return formatted
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        system: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Send chat request to Anthropic."""
        try:
            model = model or self.config.get('default_model') or 'claude-3-sonnet-20240229'
            temperature = temperature if temperature is not None else self.config.get('temperature', 0.7)
            max_tokens = max_tokens or self.config.get('max_tokens', 2000)
            
            # Extract system message if present
            system_message = system
            formatted_messages = []
            for msg in messages:
                if msg['role'] == 'system':
                    system_message = msg['content']
                else:
                    formatted_messages.append({
                        'role': msg['role'] if msg['role'] in ['user', 'assistant'] else 'user',
                        'content': msg['content']
                    })
            
            response = self.client.messages.create(
                model=model,
                messages=formatted_messages,
                system=system_message or "",
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            
            return {
                'content': response.content[0].text,
                'usage': {
                    'prompt_tokens': response.usage.input_tokens,
                    'completion_tokens': response.usage.output_tokens,
                    'total_tokens': response.usage.input_tokens + response.usage.output_tokens,
                },
                'model': response.model,
                'finish_reason': response.stop_reason,
            }
        except Exception as e:
            logger.error(f"Anthropic API error: {str(e)}")
            raise
    
    def calculate_cost(self, usage: Dict[str, int], model: str) -> float:
        """Calculate cost based on Anthropic pricing."""
        # Pricing as of 2024 (approximate)
        pricing = {
            'claude-3-opus-20240229': {'prompt': 0.015, 'completion': 0.075},
            'claude-3-sonnet-20240229': {'prompt': 0.003, 'completion': 0.015},
            'claude-3-haiku-20240307': {'prompt': 0.00025, 'completion': 0.00125},
            'claude-2.1': {'prompt': 0.008, 'completion': 0.024},
            'claude-2.0': {'prompt': 0.008, 'completion': 0.024},
        }
        
        model_pricing = pricing.get(model, pricing['claude-3-sonnet-20240229'])
        prompt_cost = (usage.get('prompt_tokens', 0) / 1000) * model_pricing['prompt']
        completion_cost = (usage.get('completion_tokens', 0) / 1000) * model_pricing['completion']
        
        return prompt_cost + completion_cost





