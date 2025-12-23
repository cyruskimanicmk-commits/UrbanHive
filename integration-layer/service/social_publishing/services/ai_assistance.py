"""
AI assistance service with tiered access control and action ledger.
"""
import json
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from django.utils import timezone
from ..models.social_job import SocialJob
from ..models.ai_ledger import AIActionLedger, AITierPolicy
from ..permissions.rbac_roles import RBACManager, SocialPublishingPermission

logger = logging.getLogger(__name__)


class AIAssistanceService:
    """
    Service for AI-assisted content creation with tiered access and audit trail.
    """

    # AI model configurations
    AI_MODELS = {
        'gpt-4': {
            'provider': 'openai',
            'max_tokens': 4096,
            'cost_per_token': 0.00003,
            'capabilities': ['text_generation', 'editing', 'analysis']
        },
        'claude-3': {
            'provider': 'anthropic',
            'max_tokens': 4096,
            'cost_per_token': 0.000015,
            'capabilities': ['text_generation', 'editing', 'analysis', 'compliance']
        },
        'gemini-pro': {
            'provider': 'google',
            'max_tokens': 3072,
            'cost_per_token': 0.00001,
            'capabilities': ['text_generation', 'editing']
        }
    }

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def request_ai_assistance(self, social_job: SocialJob, action_type: str,
                            user, prompt_data: Dict = None) -> Dict:
        """
        Process an AI assistance request with tier checking and rate limiting.
        """
        result = {
            'success': False,
            'response': None,
            'tier': None,
            'model_used': None,
            'cost_estimate': 0,
            'warnings': [],
            'errors': []
        }

        try:
            # Determine user tier
            user_tier = self._determine_user_tier(user)
            result['tier'] = user_tier

            # Check if action is allowed for tier
            if not self._is_action_allowed(user_tier, action_type):
                result['errors'].append(f'Action "{action_type}" not allowed for tier {user_tier}')
                return result

            # Check rate limits
            rate_check = self._check_rate_limits(user, user_tier)
            if not rate_check['allowed']:
                result['errors'].append(f'Rate limit exceeded: {rate_check["message"]}')
                return result

            # Prepare AI request
            ai_request = self._prepare_ai_request(social_job, action_type, prompt_data or {})

            # Select AI model
            model_name = self._select_ai_model(user_tier, action_type)
            result['model_used'] = model_name

            # Execute AI request (mock implementation)
            ai_response = self._execute_ai_request(model_name, ai_request)

            # Calculate cost estimate
            result['cost_estimate'] = self._estimate_cost(model_name, ai_response.get('tokens_used', 0))

            # Create ledger entry
            ledger_entry = AIActionLedger.create_entry(
                social_job=social_job,
                tier=user_tier,
                action_type=action_type,
                requested_by=user,
                ai_model=model_name,
                prompt=json.dumps(ai_request),
                ai_response=json.dumps(ai_response),
                processed_response=ai_response,
                processing_time_ms=ai_response.get('processing_time_ms', 0),
                token_count=ai_response.get('tokens_used', 0)
            )

            result['success'] = True
            result['response'] = ai_response
            result['ledger_id'] = str(ledger_entry.id)

        except Exception as e:
            self.logger.error(f"AI assistance request failed: {str(e)}")
            result['errors'].append(f'AI request failed: {str(e)}')

        return result

    def accept_ai_suggestion(self, ledger_id: str, user, modifications: str = None) -> bool:
        """
        Record user acceptance of AI suggestion.
        """
        try:
            ledger_entry = AIActionLedger.objects.get(id=ledger_id, requested_by=user)
            ledger_entry.record_acceptance(accepted=True, modifications=modifications)
            return True
        except AIActionLedger.DoesNotExist:
            return False

    def reject_ai_suggestion(self, ledger_id: str, user) -> bool:
        """
        Record user rejection of AI suggestion.
        """
        try:
            ledger_entry = AIActionLedger.objects.get(id=ledger_id, requested_by=user)
            ledger_entry.record_acceptance(accepted=False)
            return True
        except AIActionLedger.DoesNotExist:
            return False

    def _determine_user_tier(self, user) -> str:
        """Determine the AI assistance tier for a user."""
        # Check permissions to determine tier
        if RBACManager.has_permission(user, SocialPublishingPermission.AI_TIER_3):
            return 'tier_3'
        elif RBACManager.has_permission(user, SocialPublishingPermission.AI_TIER_2):
            return 'tier_2'
        elif RBACManager.has_permission(user, SocialPublishingPermission.AI_TIER_1):
            return 'tier_1'
        else:
            return 'tier_1'  # Default to basic tier

    def _is_action_allowed(self, tier: str, action_type: str) -> bool:
        """Check if an action is allowed for the given tier."""
        try:
            policy = AITierPolicy.objects.get(tier=tier)
            return action_type in policy.allowed_actions
        except AITierPolicy.DoesNotExist:
            # Default policies if not configured
            default_policies = {
                'tier_1': ['draft_copy', 'suggest_edit', 'generate_variants'],
                'tier_2': ['draft_copy', 'suggest_edit', 'generate_variants', 'optimize_hashtags'],
                'tier_3': ['draft_copy', 'suggest_edit', 'generate_variants', 'optimize_hashtags',
                          'sentiment_analysis', 'compliance_check']
            }
            return action_type in default_policies.get(tier, [])

    def _check_rate_limits(self, user, tier: str) -> Dict:
        """Check if user is within rate limits."""
        # Get tier policy
        try:
            policy = AITierPolicy.objects.get(tier=tier)
            hourly_limit = policy.requests_per_hour
            daily_limit = policy.requests_per_day
        except AITierPolicy.DoesNotExist:
            # Default limits
            hourly_limit = 100
            daily_limit = 1000

        # Count recent requests
        now = timezone.now()
        hour_ago = now - timedelta(hours=1)
        day_ago = now - timedelta(days=1)

        hourly_count = AIActionLedger.objects.filter(
            requested_by=user,
            requested_at__gte=hour_ago
        ).count()

        daily_count = AIActionLedger.objects.filter(
            requested_by=user,
            requested_at__gte=day_ago
        ).count()

        if hourly_count >= hourly_limit:
            return {
                'allowed': False,
                'message': f'Hourly limit exceeded ({hourly_count}/{hourly_limit})'
            }

        if daily_count >= daily_limit:
            return {
                'allowed': False,
                'message': f'Daily limit exceeded ({daily_count}/{daily_limit})'
            }

        return {'allowed': True}

    def _prepare_ai_request(self, social_job: SocialJob, action_type: str,
                           prompt_data: Dict) -> Dict:
        """Prepare AI request based on action type and job context."""
        base_request = {
            'action_type': action_type,
            'platform': social_job.channel,
            'post_type': social_job.post_type,
            'business_context': {
                'anchor_type': social_job.business_anchor_type,
                'anchor_id': str(social_job.business_anchor_id)
            }
        }

        if action_type == 'draft_copy':
            base_request.update({
                'task': 'Generate initial post content',
                'topic': prompt_data.get('topic', ''),
                'tone': prompt_data.get('tone', 'professional'),
                'max_length': self._get_max_length(social_job.channel),
            })

        elif action_type == 'suggest_edit':
            base_request.update({
                'task': 'Suggest improvements to existing content',
                'current_content': social_job.content,
                'improvement_focus': prompt_data.get('focus', 'clarity'),
            })

        elif action_type == 'generate_variants':
            base_request.update({
                'task': 'Generate content variations',
                'base_content': social_job.content,
                'num_variants': min(prompt_data.get('count', 3), 5),
            })

        elif action_type == 'optimize_hashtags':
            base_request.update({
                'task': 'Suggest relevant hashtags',
                'content': social_job.content,
                'platform': social_job.channel,
                'max_hashtags': 10,
            })

        elif action_type == 'sentiment_analysis':
            base_request.update({
                'task': 'Analyze sentiment and tone',
                'content': social_job.content,
            })

        elif action_type == 'compliance_check':
            base_request.update({
                'task': 'Check content for compliance issues',
                'content': social_job.content,
                'links': social_job.links,
            })

        return base_request

    def _select_ai_model(self, tier: str, action_type: str) -> str:
        """Select appropriate AI model based on tier and action."""
        # Tier-based model selection
        tier_models = {
            'tier_1': ['gemini-pro'],  # Cost-effective for basic tasks
            'tier_2': ['claude-3', 'gpt-4'],  # Better models for enhanced features
            'tier_3': ['gpt-4', 'claude-3']  # Best models for advanced features
        }

        available_models = tier_models.get(tier, ['gemini-pro'])

        # Action-based model selection
        if action_type in ['compliance_check', 'sentiment_analysis']:
            # Prefer Claude for analysis tasks
            if 'claude-3' in available_models:
                return 'claude-3'

        # Default to first available model
        return available_models[0]

    def _execute_ai_request(self, model_name: str, request_data: Dict) -> Dict:
        """Execute AI request (mock implementation)."""
        # In real implementation, would call actual AI APIs
        import time
        import random

        # Simulate processing time
        processing_time = random.randint(500, 3000)  # 0.5-3 seconds
        time.sleep(processing_time / 1000)  # Convert to seconds

        # Mock responses based on action type
        action_type = request_data.get('action_type')

        if action_type == 'draft_copy':
            response = {
                'content': f"Sample post content for {request_data.get('platform')} about {request_data.get('topic', 'topic')}",
                'hashtags': ['#sample', '#content', '#social'],
                'character_count': 150
            }
        elif action_type == 'suggest_edit':
            response = {
                'suggestions': [
                    'Consider making the opening more engaging',
                    'Add a call-to-action at the end',
                    'Use more specific language'
                ],
                'improved_content': "Improved version of the content..."
            }
        elif action_type == 'generate_variants':
            response = {
                'variants': [
                    'Variant 1 content...',
                    'Variant 2 content...',
                    'Variant 3 content...'
                ]
            }
        elif action_type == 'optimize_hashtags':
            response = {
                'hashtags': ['#realestate', '#property', '#homes', '#urbanhive'],
                'explanation': 'Selected hashtags based on content relevance and popularity'
            }
        elif action_type == 'sentiment_analysis':
            response = {
                'sentiment': 'positive',
                'confidence': 0.85,
                'tone': 'professional',
                'suggestions': ['Content maintains appropriate professional tone']
            }
        elif action_type == 'compliance_check':
            response = {
                'compliant': True,
                'issues': [],
                'recommendations': ['Consider adding disclaimer for advertising content']
            }
        else:
            response = {'error': 'Unknown action type'}

        return {
            'response': response,
            'model_used': model_name,
            'tokens_used': random.randint(100, 1000),
            'processing_time_ms': processing_time,
            'timestamp': datetime.utcnow().isoformat()
        }

    def _estimate_cost(self, model_name: str, tokens_used: int) -> float:
        """Estimate cost of AI request."""
        model_config = self.AI_MODELS.get(model_name, {})
        cost_per_token = model_config.get('cost_per_token', 0.00001)
        return tokens_used * cost_per_token

    def _get_max_length(self, channel: str) -> int:
        """Get maximum content length for platform."""
        limits = {
            'x': 280,
            'facebook': 63206,
            'instagram': 2200,
            'tiktok': 2200,
            'linkedin': 3000
        }
        return limits.get(channel, 280)

    def get_user_ai_stats(self, user, days: int = 30) -> Dict:
        """Get AI usage statistics for a user."""
        since_date = timezone.now() - timedelta(days=days)

        stats = AIActionLedger.objects.filter(
            requested_by=user,
            requested_at__gte=since_date
        ).aggregate(
            total_requests=Count('id'),
            avg_processing_time=Avg('processing_time_ms'),
            total_tokens=Sum('token_count'),
            acceptance_rate=Avg(Case(
                When(user_accepted=True, then=1),
                When(user_accepted=False, then=0),
                default=None
            ))
        )

        # Calculate cost estimate
        total_tokens = stats['total_tokens'] or 0
        avg_cost_per_token = sum(m['cost_per_token'] for m in self.AI_MODELS.values()) / len(self.AI_MODELS)
        estimated_cost = total_tokens * avg_cost_per_token

        return {
            'period_days': days,
            'total_requests': stats['total_requests'] or 0,
            'avg_processing_time_ms': stats['avg_processing_time'] or 0,
            'total_tokens': total_tokens,
            'estimated_cost': estimated_cost,
            'acceptance_rate': stats['acceptance_rate'] or 0
        }

    def get_ai_action_history(self, social_job: SocialJob) -> List[Dict]:
        """Get AI action history for a social job."""
        entries = AIActionLedger.objects.filter(
            social_job=social_job
        ).order_by('-requested_at')

        return [{
            'id': str(entry.id),
            'tier': entry.tier,
            'action_type': entry.action_type,
            'ai_model': entry.ai_model,
            'requested_at': entry.requested_at.isoformat(),
            'user_accepted': entry.user_accepted,
            'processing_time_ms': entry.processing_time_ms,
            'token_count': entry.token_count
        } for entry in entries]

    def generate_ai_report(self, start_date: datetime, end_date: datetime) -> Dict:
        """Generate comprehensive AI usage report."""
        entries = AIActionLedger.objects.filter(
            requested_at__gte=start_date,
            requested_at__lte=end_date
        )

        # Aggregate by various dimensions
        report = {
            'period': {
                'start': start_date.isoformat(),
                'end': end_date.isoformat()
            },
            'summary': {
                'total_requests': entries.count(),
                'unique_users': entries.values('requested_by').distinct().count(),
                'total_tokens': sum(e.token_count for e in entries),
                'avg_processing_time_ms': entries.aggregate(avg=Avg('processing_time_ms'))['avg'] or 0
            },
            'by_tier': {},
            'by_action': {},
            'by_model': {},
            'acceptance_rates': {}
        }

        # Group by tier
        for entry in entries:
            tier = entry.tier
            if tier not in report['by_tier']:
                report['by_tier'][tier] = 0
            report['by_tier'][tier] += 1

        # Group by action type
        for entry in entries:
            action = entry.action_type
            if action not in report['by_action']:
                report['by_action'][action] = 0
            report['by_action'][action] += 1

        # Group by model
        for entry in entries:
            model = entry.ai_model
            if model not in report['by_model']:
                report['by_model'][model] = 0
            report['by_model'][model] += 1

        # Calculate acceptance rates
        for tier in report['by_tier'].keys():
            tier_entries = entries.filter(tier=tier)
            accepted = tier_entries.filter(user_accepted=True).count()
            total = tier_entries.exclude(user_accepted=None).count()
            report['acceptance_rates'][tier] = accepted / total if total > 0 else 0

        return report
