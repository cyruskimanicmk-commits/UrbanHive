"""
Pre-built AI workflows for real estate operations.
"""
import logging
from typing import Dict, Any, Optional
from django.contrib.auth import get_user_model

from .gateway import AIGateway
from .models import AIWorkflow, AIProvider, AIConsentType

User = get_user_model()
logger = logging.getLogger(__name__)


class WorkflowEngine:
    """Engine for executing AI workflows."""
    
    def __init__(self, user: User):
        """Initialize workflow engine for a user."""
        self.user = user
        self.gateway = AIGateway(user)
    
    def qualify_lead(self, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Qualify a lead using AI.
        
        Args:
            lead_data: Lead data dictionary
        
        Returns:
            Qualification result with score and insights
        """
        # Get or create workflow
        workflow, _ = AIWorkflow.objects.get_or_create(
            name='Lead Qualification',
            defaults={
                'description': 'AI-powered lead qualification and scoring',
                'provider': AIProvider.ANTHROPIC,
                'model': 'claude-3-sonnet-20240229',
                'system_prompt': (
                    "You are a real estate lead qualification expert. "
                    "Analyze leads and provide qualification scores, conversion likelihood, "
                    "recommended next actions, and risk factors."
                ),
                'prompt_template': (
                    "Analyze this real estate lead and provide:\n"
                    "1. Qualification score (0-100)\n"
                    "2. Likelihood to convert (Low/Medium/High)\n"
                    "3. Recommended next actions (list)\n"
                    "4. Risk factors (list)\n\n"
                    "Lead Data:\n"
                    "- Source: {source}\n"
                    "- Location: {location}\n"
                    "- Budget: {budget}\n"
                    "- Timeline: {timeline}\n"
                    "- Notes: {notes}\n"
                ),
                'required_consents': [AIConsentType.AI_LEAD_ANALYSIS],
                'is_public': True,
                'enabled': True,
            }
        )
        
        # Prepare input data
        input_data = {
            'source': lead_data.get('source', 'Unknown'),
            'location': lead_data.get('location', 'Not specified'),
            'budget': lead_data.get('budget', 'Not specified'),
            'timeline': lead_data.get('timeline', 'Not specified'),
            'notes': lead_data.get('notes', ''),
        }
        
        # Execute workflow
        result = self.gateway.execute_workflow(
            workflow_id=str(workflow.id),
            input_data=input_data
        )
        
        return result
    
    def match_properties(self, lead_preferences: Dict[str, Any], properties: list) -> Dict[str, Any]:
        """
        Match properties to lead preferences using AI.
        
        Args:
            lead_preferences: Lead preferences dictionary
            properties: List of property dictionaries
        
        Returns:
            Property matching results with scores
        """
        # Get or create workflow
        workflow, _ = AIWorkflow.objects.get_or_create(
            name='Property Matching',
            defaults={
                'description': 'AI-powered property matching based on lead preferences',
                'provider': AIProvider.GOOGLE,
                'model': 'gemini-pro',
                'system_prompt': (
                    "You are a real estate property matching expert. "
                    "Match properties to lead preferences and provide scores and recommendations."
                ),
                'prompt_template': (
                    "Match these properties to the lead preferences:\n\n"
                    "Lead Preferences:\n"
                    "- Budget: {budget}\n"
                    "- Location: {location}\n"
                    "- Property Type: {property_type}\n"
                    "- Size: {size}\n"
                    "- Features: {features}\n\n"
                    "Properties:\n{properties}\n\n"
                    "Provide:\n"
                    "1. Top 3 matches with scores (0-100)\n"
                    "2. Reasons for each match\n"
                    "3. Recommendations"
                ),
                'required_consents': [AIConsentType.AI_PROPERTY_MATCHING],
                'is_public': True,
                'enabled': True,
            }
        )
        
        # Format properties for prompt
        properties_text = "\n".join([
            f"- {p.get('name', 'Property')}: {p.get('price')} KES, {p.get('location')}, {p.get('size')}"
            for p in properties[:10]  # Limit to 10 properties
        ])
        
        input_data = {
            'budget': lead_preferences.get('budget', 'Not specified'),
            'location': lead_preferences.get('location', 'Not specified'),
            'property_type': lead_preferences.get('property_type', 'Any'),
            'size': lead_preferences.get('size', 'Not specified'),
            'features': ', '.join(lead_preferences.get('features', [])),
            'properties': properties_text,
        }
        
        result = self.gateway.execute_workflow(
            workflow_id=str(workflow.id),
            input_data=input_data
        )
        
        return result
    
    def generate_document(self, document_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate document using AI.
        
        Args:
            document_type: Type of document (contract, email, report)
            data: Document data
        
        Returns:
            Generated document content
        """
        workflow_name = f'Document Generation - {document_type.title()}'
        
        # Get or create workflow
        workflow, _ = AIWorkflow.objects.get_or_create(
            name=workflow_name,
            defaults={
                'description': f'AI-powered {document_type} generation',
                'provider': AIProvider.MICROSOFT,
                'model': 'gpt-4',
                'system_prompt': (
                    f"You are a professional document generator. "
                    f"Generate {document_type} documents based on provided data."
                ),
                'prompt_template': (
                    f"Generate a {document_type} with the following information:\n\n"
                    "{data}\n\n"
                    "Ensure the document is professional, clear, and complete."
                ),
                'required_consents': [AIConsentType.AI_DOCUMENT_GENERATION],
                'is_public': True,
                'enabled': True,
            }
        )
        
        input_data = {
            'data': str(data),
        }
        
        result = self.gateway.execute_workflow(
            workflow_id=str(workflow.id),
            input_data=input_data
        )
        
        return result
    
    def analyze_market(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze real estate market data using AI.
        
        Args:
            market_data: Market data dictionary
        
        Returns:
            Market analysis results
        """
        workflow, _ = AIWorkflow.objects.get_or_create(
            name='Market Analysis',
            defaults={
                'description': 'AI-powered real estate market analysis',
                'provider': AIProvider.ALBERT,
                'model': 'albert-market-insights',
                'system_prompt': (
                    "You are a real estate market analyst. "
                    "Analyze market data and provide insights, trends, and predictions."
                ),
                'prompt_template': (
                    "Analyze this real estate market data:\n\n"
                    "{market_data}\n\n"
                    "Provide:\n"
                    "1. Market trends\n"
                    "2. Price analysis\n"
                    "3. Demand indicators\n"
                    "4. Recommendations"
                ),
                'required_consents': [AIConsentType.AI_PROCESSING],
                'is_public': True,
                'enabled': True,
            }
        )
        
        input_data = {
            'market_data': str(market_data),
        }
        
        result = self.gateway.execute_workflow(
            workflow_id=str(workflow.id),
            input_data=input_data
        )
        
        return result





