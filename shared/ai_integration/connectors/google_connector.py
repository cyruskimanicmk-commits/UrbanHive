"""
Google (Gemini) connector.
"""
import logging
from typing import Dict, Any, List, Optional
import google.generativeai as genai
from .base import BaseAIConnector

logger = logging.getLogger(__name__)


class GoogleGeminiConnector(BaseAIConnector):
    """Connector for Google Gemini API."""
    
    def __init__(self, config: Dict[str, Any], user_id: Optional[str] = None):
        super().__init__(config, user_id)
        self.api_key = config.get('api_key')
        genai.configure(api_key=self.api_key)
    
    def get_required_config_fields(self) -> List[str]:
        return ['api_key']
    
    def get_available_models(self) -> List[str]:
        """Get list of available Gemini models."""
        return [
            'gemini-pro',
            'gemini-pro-vision',
            'gemini-ultra',
        ]
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Send chat request to Google Gemini."""
        try:
            model = model or self.config.get('default_model') or 'gemini-pro'
            temperature = temperature if temperature is not None else self.config.get('temperature', 0.7)
            max_tokens = max_tokens or self.config.get('max_tokens', 2000)
            citations = self.format_citations(kwargs.get("grounding_sources"))
            
            # Configure model
            generation_config = {
                'temperature': temperature,
                'max_output_tokens': max_tokens,
            }
            
            # Create model instance
            gemini_model = genai.GenerativeModel(
                model_name=model,
                generation_config=generation_config
            )
            
            # Format messages for Gemini
            # Gemini uses a different format - combine messages into a single prompt
            # or use chat history
            chat_history = []
            current_message = ""
            
            for msg in messages:
                if msg['role'] == 'user':
                    if current_message:
                        chat_history.append({'role': 'user', 'parts': [current_message]})
                        current_message = ""
                    current_message = msg['content']
                elif msg['role'] == 'assistant':
                    if current_message:
                        chat_history.append({'role': 'user', 'parts': [current_message]})
                        current_message = ""
                    chat_history.append({'role': 'model', 'parts': [msg['content']]})
            
            if current_message:
                chat_history.append({'role': 'user', 'parts': [current_message]})
            
            # Start chat if we have history, otherwise generate content
            if len(chat_history) > 1:
                chat = gemini_model.start_chat(history=chat_history[:-1])
                response = chat.send_message(chat_history[-1]['parts'][0])
            else:
                response = gemini_model.generate_content(chat_history[0]['parts'][0] if chat_history else current_message)
            
            # Extract usage info (Gemini doesn't always provide this)
            usage = {
                'prompt_tokens': getattr(response.usage_metadata, 'prompt_token_count', 0) if hasattr(response, 'usage_metadata') else 0,
                'completion_tokens': getattr(response.usage_metadata, 'candidates_token_count', 0) if hasattr(response, 'usage_metadata') else 0,
                'total_tokens': getattr(response.usage_metadata, 'total_token_count', 0) if hasattr(response, 'usage_metadata') else 0,
            }
            
            return {
                'content': response.text,
                'usage': usage,
                'model': model,
                'finish_reason': getattr(response.candidates[0], 'finish_reason', 'STOP') if response.candidates else 'STOP',
                'citations': citations,
            }
        except Exception as e:
            logger.error(f"Google Gemini API error: {str(e)}")
            raise
    
    def calculate_cost(self, usage: Dict[str, int], model: str) -> float:
        """Calculate cost based on Google Gemini pricing."""
        # Pricing as of 2024 (approximate)
        pricing = {
            'gemini-pro': {'prompt': 0.0005, 'completion': 0.0015},
            'gemini-pro-vision': {'prompt': 0.0005, 'completion': 0.0015},
            'gemini-ultra': {'prompt': 0.00125, 'completion': 0.005},
        }
        
        model_pricing = pricing.get(model, pricing['gemini-pro'])
        prompt_cost = (usage.get('prompt_tokens', 0) / 1000) * model_pricing['prompt']
        completion_cost = (usage.get('completion_tokens', 0) / 1000) * model_pricing['completion']
        
        return prompt_cost + completion_cost





