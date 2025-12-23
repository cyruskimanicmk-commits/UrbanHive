"""
AI Copilot System for REMS and CRM.

Provides controlled AI assistance for:
- Drafting ad copy
- Creating SEO briefs
- Summarizing weekly performance
- Suggesting budget reallocations
- Generating weekly strategy reports

High-impact changes require Admin 1/Admin 2 approval with full audit logs.
"""
import uuid
import json
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from celery import shared_task
from celery.schedules import crontab


class AIActionRiskLevel(Enum):
    """Risk levels for AI actions."""
    LOW = 'low'
    MEDIUM = 'medium'
    HIGH = 'high'
    CRITICAL = 'critical'


class AIActionCategory(Enum):
    """Categories of AI actions."""
    CONTENT = 'content'
    ANALYTICS = 'analytics'
    BUDGET = 'budget'
    AUDIENCE = 'audience'
    TRACKING = 'tracking'
    PUBLISHING = 'publishing'


class AIActionDefinition:
    """
    Defines AI actions with their risk levels and approval requirements.
    """
    
    ACTIONS = {
        # Low-risk actions (auto-approved)
        'draft_ad_copy': {
            'name': 'Draft Ad Copy',
            'description': 'Generate draft ad copy for a listing',
            'category': AIActionCategory.CONTENT,
            'risk_level': AIActionRiskLevel.LOW,
            'approval_required': False,
            'audit_required': True,
            'allowed_roles': ['marketing_staff', 'marketing_manager', 'admin_1', 'admin_2']
        },
        'create_seo_brief': {
            'name': 'Create SEO Brief',
            'description': 'Generate SEO content brief for a location or listing',
            'category': AIActionCategory.CONTENT,
            'risk_level': AIActionRiskLevel.LOW,
            'approval_required': False,
            'audit_required': True,
            'allowed_roles': ['marketing_staff', 'marketing_manager', 'admin_1', 'admin_2']
        },
        'summarize_weekly_performance': {
            'name': 'Summarize Weekly Performance',
            'description': 'Generate weekly performance summary report',
            'category': AIActionCategory.ANALYTICS,
            'risk_level': AIActionRiskLevel.LOW,
            'approval_required': False,
            'audit_required': True,
            'allowed_roles': ['sales_staff', 'sales_manager', 'marketing_staff', 'marketing_manager', 'admin_1', 'admin_2']
        },
        'analyze_lead_quality': {
            'name': 'Analyze Lead Quality',
            'description': 'Analyze lead quality and suggest improvements',
            'category': AIActionCategory.ANALYTICS,
            'risk_level': AIActionRiskLevel.LOW,
            'approval_required': False,
            'audit_required': True,
            'allowed_roles': ['sales_manager', 'marketing_manager', 'admin_1', 'admin_2']
        },
        
        # Medium-risk actions (manager approval)
        'suggest_budget_reallocation': {
            'name': 'Suggest Budget Reallocation',
            'description': 'AI recommendation for reallocating ad budget',
            'category': AIActionCategory.BUDGET,
            'risk_level': AIActionRiskLevel.MEDIUM,
            'approval_required': True,
            'approver_roles': ['marketing_manager', 'admin_1', 'admin_2'],
            'audit_required': True,
            'allowed_roles': ['marketing_manager', 'admin_1', 'admin_2']
        },
        'generate_audience_segment': {
            'name': 'Generate Audience Segment',
            'description': 'Create new audience segment based on AI analysis',
            'category': AIActionCategory.AUDIENCE,
            'risk_level': AIActionRiskLevel.MEDIUM,
            'approval_required': True,
            'approver_roles': ['marketing_manager', 'admin_1', 'admin_2'],
            'audit_required': True,
            'allowed_roles': ['marketing_manager', 'admin_1', 'admin_2']
        },
        'optimize_campaign_targeting': {
            'name': 'Optimize Campaign Targeting',
            'description': 'Suggest targeting improvements for campaigns',
            'category': AIActionCategory.AUDIENCE,
            'risk_level': AIActionRiskLevel.MEDIUM,
            'approval_required': True,
            'approver_roles': ['marketing_manager', 'admin_1', 'admin_2'],
            'audit_required': True,
            'allowed_roles': ['marketing_manager', 'admin_1', 'admin_2']
        },
        
        # High-risk actions (Admin 1/Admin 2 approval)
        'publish_content': {
            'name': 'Publish Content',
            'description': 'Publish AI-generated content to public channels',
            'category': AIActionCategory.PUBLISHING,
            'risk_level': AIActionRiskLevel.HIGH,
            'approval_required': True,
            'approver_roles': ['admin_1', 'admin_2'],
            'audit_required': True,
            'allowed_roles': ['admin_1', 'admin_2']
        },
        'modify_ad_spend': {
            'name': 'Modify Ad Spend',
            'description': 'Apply AI-recommended spend changes',
            'category': AIActionCategory.BUDGET,
            'risk_level': AIActionRiskLevel.HIGH,
            'approval_required': True,
            'approver_roles': ['admin_1', 'admin_2'],
            'audit_required': True,
            'allowed_roles': ['admin_1', 'admin_2']
        },
        'edit_audience_targeting': {
            'name': 'Edit Audience Targeting',
            'description': 'Apply AI-recommended targeting changes',
            'category': AIActionCategory.AUDIENCE,
            'risk_level': AIActionRiskLevel.HIGH,
            'approval_required': True,
            'approver_roles': ['admin_1', 'admin_2'],
            'audit_required': True,
            'allowed_roles': ['admin_1', 'admin_2']
        },
        'change_tracking_config': {
            'name': 'Change Tracking Config',
            'description': 'Modify tracking or attribution configuration',
            'category': AIActionCategory.TRACKING,
            'risk_level': AIActionRiskLevel.HIGH,
            'approval_required': True,
            'approver_roles': ['admin_1', 'admin_2'],
            'audit_required': True,
            'allowed_roles': ['admin_1', 'admin_2']
        },
    }
    
    @classmethod
    def get_action(cls, action_name: str) -> Optional[Dict]:
        return cls.ACTIONS.get(action_name)
    
    @classmethod
    def get_actions_by_risk(cls, risk_level: AIActionRiskLevel) -> List[str]:
        return [
            name for name, config in cls.ACTIONS.items()
            if config['risk_level'] == risk_level
        ]


class AIActionLog(models.Model):
    """
    Audit log for all AI actions.
    Every AI-generated action is reviewable, attributable, and auditable.
    """
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('awaiting_approval', 'Awaiting Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Action details
    action_name = models.CharField(max_length=100, db_index=True)
    action_category = models.CharField(max_length=50)
    risk_level = models.CharField(max_length=20)
    
    # Input/Output
    input_params = models.JSONField(default=dict)
    output_result = models.JSONField(default=dict, blank=True)
    
    # Attribution
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='ai_action_requests'
    )
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Approval workflow
    approval_required = models.BooleanField(default=False)
    approval_request = models.ForeignKey(
        'AIApprovalRequest',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='action_logs'
    )
    
    # Execution
    executed_at = models.DateTimeField(null=True, blank=True)
    execution_duration_ms = models.IntegerField(null=True, blank=True)
    
    # Error handling
    error_message = models.TextField(blank=True)
    
    # AI Model info
    ai_model = models.CharField(max_length=100, default='gpt-4')
    ai_prompt_hash = models.CharField(max_length=64, blank=True)
    ai_response_hash = models.CharField(max_length=64, blank=True)
    
    # Content integrity
    content_hash = models.CharField(max_length=64, blank=True, help_text="Hash of generated content")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'ai_action_logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['action_name', 'status']),
            models.Index(fields=['requested_by', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.action_name} by {self.requested_by} ({self.status})"


class AIApprovalRequest(models.Model):
    """
    Approval request for high-impact AI actions.
    """
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('expired', 'Expired'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Action reference
    action_name = models.CharField(max_length=100)
    action_params = models.JSONField(default=dict)
    action_result = models.JSONField(default=dict, blank=True)
    
    # Request
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='ai_approval_requests'
    )
    request_reason = models.TextField(blank=True)
    
    # Required approvers
    required_approver_roles = models.JSONField(default=list)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Approval
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ai_approvals_granted'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    approval_notes = models.TextField(blank=True)
    
    # Rejection
    rejected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ai_approvals_rejected'
    )
    rejected_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    
    # Expiration
    expires_at = models.DateTimeField()
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'ai_approval_requests'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Approval for {self.action_name} ({self.status})"
    
    def is_expired(self) -> bool:
        return timezone.now() > self.expires_at


class AICopilot:
    """
    Main AI Copilot service.
    Executes AI actions with governance controls.
    """
    
    def __init__(self):
        self.openai_api_key = getattr(settings, 'OPENAI_API_KEY', '')
    
    def execute_action(
        self,
        user,
        action_name: str,
        params: Dict,
        reason: str = ''
    ) -> Dict:
        """
        Execute an AI action with governance checks.
        
        Returns result or approval request ID if approval required.
        """
        # Get action definition
        action_def = AIActionDefinition.get_action(action_name)
        if not action_def:
            raise ValueError(f"Unknown AI action: {action_name}")
        
        # Check user permissions
        user_roles = self._get_user_roles(user)
        if not any(role in action_def['allowed_roles'] for role in user_roles):
            raise PermissionError(f"User does not have permission for action: {action_name}")
        
        # Create action log
        action_log = AIActionLog.objects.create(
            action_name=action_name,
            action_category=action_def['category'].value,
            risk_level=action_def['risk_level'].value,
            input_params=params,
            requested_by=user,
            approval_required=action_def['approval_required'],
            status='pending'
        )
        
        # Check if approval is required
        if action_def['approval_required']:
            approval = self._create_approval_request(
                user=user,
                action_name=action_name,
                action_def=action_def,
                params=params,
                reason=reason
            )
            
            action_log.status = 'awaiting_approval'
            action_log.approval_request = approval
            action_log.save()
            
            return {
                'status': 'awaiting_approval',
                'approval_id': str(approval.id),
                'message': f"Action '{action_name}' requires approval from {action_def['approver_roles']}"
            }
        
        # Execute immediately
        return self._execute_action(action_log, action_def, params)
    
    def approve_action(
        self,
        user,
        approval_id: str,
        notes: str = ''
    ) -> Dict:
        """Approve a pending AI action."""
        approval = AIApprovalRequest.objects.get(id=approval_id)
        
        if approval.status != 'pending':
            raise ValueError(f"Approval is not pending: {approval.status}")
        
        if approval.is_expired():
            approval.status = 'expired'
            approval.save()
            raise ValueError("Approval request has expired")
        
        # Check approver has correct role
        user_roles = self._get_user_roles(user)
        required_roles = approval.required_approver_roles
        
        if not any(role in required_roles for role in user_roles):
            raise PermissionError(f"User does not have approval permission. Required: {required_roles}")
        
        # Cannot approve own request
        if approval.requested_by == user:
            raise PermissionError("Cannot approve your own request")
        
        # Mark as approved
        approval.status = 'approved'
        approval.approved_by = user
        approval.approved_at = timezone.now()
        approval.approval_notes = notes
        approval.save()
        
        # Execute the action
        action_log = approval.action_logs.first()
        if action_log:
            action_def = AIActionDefinition.get_action(approval.action_name)
            return self._execute_action(action_log, action_def, approval.action_params)
        
        return {'status': 'approved', 'message': 'Action approved but no action log found'}
    
    def reject_action(
        self,
        user,
        approval_id: str,
        reason: str = ''
    ) -> Dict:
        """Reject a pending AI action."""
        approval = AIApprovalRequest.objects.get(id=approval_id)
        
        if approval.status != 'pending':
            raise ValueError(f"Approval is not pending: {approval.status}")
        
        approval.status = 'rejected'
        approval.rejected_by = user
        approval.rejected_at = timezone.now()
        approval.rejection_reason = reason
        approval.save()
        
        # Update action log
        action_log = approval.action_logs.first()
        if action_log:
            action_log.status = 'rejected'
            action_log.save()
        
        return {'status': 'rejected', 'message': 'Action rejected'}
    
    def _create_approval_request(
        self,
        user,
        action_name: str,
        action_def: Dict,
        params: Dict,
        reason: str
    ) -> AIApprovalRequest:
        """Create an approval request for a high-risk action."""
        approval = AIApprovalRequest.objects.create(
            action_name=action_name,
            action_params=params,
            requested_by=user,
            request_reason=reason,
            required_approver_roles=action_def['approver_roles'],
            expires_at=timezone.now() + timedelta(hours=24)
        )
        
        # Notify approvers (would send email/notification)
        self._notify_approvers(approval)
        
        return approval
    
    def _execute_action(
        self,
        action_log: AIActionLog,
        action_def: Dict,
        params: Dict
    ) -> Dict:
        """Execute the AI action."""
        import time
        import hashlib
        
        start_time = time.time()
        
        try:
            # Route to specific action handler
            handler = getattr(self, f'_handle_{action_log.action_name}', None)
            if handler:
                result = handler(params)
            else:
                result = {'error': f'No handler for action: {action_log.action_name}'}
            
            # Calculate hashes for content integrity
            content_hash = hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()
            
            # Update action log
            action_log.status = 'completed'
            action_log.output_result = result
            action_log.executed_at = timezone.now()
            action_log.execution_duration_ms = int((time.time() - start_time) * 1000)
            action_log.content_hash = content_hash
            action_log.save()
            
            return {
                'status': 'completed',
                'result': result,
                'action_log_id': str(action_log.id)
            }
        
        except Exception as e:
            action_log.status = 'failed'
            action_log.error_message = str(e)
            action_log.save()
            
            return {
                'status': 'failed',
                'error': str(e),
                'action_log_id': str(action_log.id)
            }
    
    def _get_user_roles(self, user) -> List[str]:
        """Get user's roles for permission checking."""
        roles = []
        
        if user.is_superuser:
            roles.extend(['admin_1', 'admin_2'])
        
        # Check for specific role assignments
        if hasattr(user, 'user_roles'):
            roles.extend([ur.role.slug for ur in user.user_roles.all()])
        
        # Default role based on staff status
        if user.is_staff:
            roles.append('staff')
        
        return roles
    
    def _notify_approvers(self, approval: AIApprovalRequest):
        """Send notifications to approvers."""
        # Would send email/push notification
        pass
    
    # Action Handlers
    def _handle_draft_ad_copy(self, params: Dict) -> Dict:
        """Generate draft ad copy for a listing."""
        listing_id = params.get('listing_id')
        platform = params.get('platform', 'facebook')
        tone = params.get('tone', 'professional')
        
        # In production, this would call OpenAI API
        # Simplified response for now
        return {
            'headline': f"Prime Investment Opportunity",
            'primary_text': "Discover your dream plot in Kenya's most sought-after location. Ready for development with complete documentation.",
            'description': "Limited plots available. Secure your future today!",
            'cta': "Learn More",
            'platform': platform,
            'tone': tone,
            'variants': [
                {
                    'headline': "Your Land, Your Legacy",
                    'primary_text': "Own a piece of Kenya's growth story. Freehold tenure, ready for building.",
                    'description': "Schedule a free site visit today."
                }
            ]
        }
    
    def _handle_create_seo_brief(self, params: Dict) -> Dict:
        """Generate SEO content brief."""
        target_keyword = params.get('keyword')
        location = params.get('location')
        content_type = params.get('content_type', 'location_page')
        
        return {
            'primary_keyword': target_keyword,
            'secondary_keywords': [
                f"land for sale {location}",
                f"plots in {location}",
                f"investment land {location}",
                f"{location} property"
            ],
            'title_suggestions': [
                f"Land for Sale in {location} | UrbanHive",
                f"Buy Plots in {location} - Verified Listings",
                f"{location} Land Investment Opportunities"
            ],
            'content_outline': [
                f"Introduction to {location}",
                "Investment Potential",
                "Available Property Types",
                "Price Ranges",
                "Amenities and Infrastructure",
                "How to Buy",
                "FAQs"
            ],
            'target_word_count': 1500,
            'internal_links': [],
            'competitor_analysis': {}
        }
    
    def _handle_summarize_weekly_performance(self, params: Dict) -> Dict:
        """Generate weekly performance summary."""
        date_from = params.get('date_from')
        date_to = params.get('date_to')
        
        # Would aggregate actual data
        return {
            'period': f"{date_from} to {date_to}",
            'highlights': [
                "Lead volume increased 15% week-over-week",
                "Cost per lead improved to KES 380 (down from KES 420)",
                "Machakos properties showing highest engagement"
            ],
            'metrics': {
                'total_spend': 250000,
                'total_leads': 658,
                'cost_per_lead': 380,
                'site_visits_booked': 45,
                'deposits_received': 8
            },
            'top_performers': [
                {'listing': 'Machakos Matatuu Plot A15', 'leads': 45},
                {'listing': 'Kiambu Juja Farm Phase 2', 'leads': 38}
            ],
            'recommendations': [
                "Increase budget on Instagram Reels - 2x ROAS vs Feed",
                "Pause underperforming campaign in Turkana",
                "Test video testimonials for Machakos properties"
            ]
        }
    
    def _handle_suggest_budget_reallocation(self, params: Dict) -> Dict:
        """Generate budget reallocation suggestions."""
        return {
            'current_allocation': {
                'facebook': {'budget': 100000, 'roas': 2.1},
                'instagram': {'budget': 80000, 'roas': 2.8},
                'google': {'budget': 70000, 'roas': 1.8}
            },
            'suggested_allocation': {
                'facebook': {'budget': 80000, 'expected_roas': 2.3},
                'instagram': {'budget': 120000, 'expected_roas': 2.9},
                'google': {'budget': 50000, 'expected_roas': 2.0}
            },
            'rationale': "Instagram showing highest ROAS. Recommend shifting 20% of Facebook budget and 30% of Google budget to Instagram.",
            'expected_improvement': {
                'leads': '+12%',
                'roas': '+0.3'
            }
        }


# Weekly Report Generator
class WeeklyReportGenerator:
    """
    Generates weekly AI performance reports.
    Creates tasks in REMS inbox with SLAs, reminders, and escalation rules.
    """
    
    def generate_report(self) -> Dict:
        """Generate comprehensive weekly performance report."""
        now = timezone.now()
        week_start = now - timedelta(days=7)
        
        report_data = {
            'period': {
                'start': week_start.isoformat(),
                'end': now.isoformat()
            },
            'performance_summary': self._get_performance_summary(week_start, now),
            'planned_vs_actual': self._compare_planned_vs_actual(week_start, now),
            'underperformers': self._identify_underperformers(week_start, now),
            'recommendations': self._generate_recommendations(week_start, now),
            'tasks': []
        }
        
        # Create tasks for recommendations
        for rec in report_data['recommendations']:
            if rec['priority'] in ['high', 'critical']:
                task = self._create_task_for_recommendation(rec)
                report_data['tasks'].append(task)
        
        return report_data
    
    def _get_performance_summary(self, start: datetime, end: datetime) -> Dict:
        """Get performance metrics for the period."""
        return {
            'total_spend': 250000,
            'total_impressions': 2500000,
            'total_clicks': 75000,
            'total_leads': 658,
            'total_site_visits': 45,
            'total_deposits': 8,
            'cost_per_lead': 380,
            'click_to_lead_rate': 0.88,
            'lead_to_visit_rate': 6.8,
            'visit_to_deposit_rate': 17.8
        }
    
    def _compare_planned_vs_actual(self, start: datetime, end: datetime) -> Dict:
        """Compare planned targets vs actual performance."""
        return {
            'leads': {'planned': 700, 'actual': 658, 'variance': -6.0},
            'cost_per_lead': {'planned': 400, 'actual': 380, 'variance': 5.0},
            'site_visits': {'planned': 50, 'actual': 45, 'variance': -10.0},
            'deposits': {'planned': 10, 'actual': 8, 'variance': -20.0}
        }
    
    def _identify_underperformers(self, start: datetime, end: datetime) -> List[Dict]:
        """Identify underperforming listings and locations."""
        return [
            {
                'type': 'listing',
                'id': 'listing-1',
                'name': 'Turkana Starter Plot',
                'issue': 'Zero leads in 7 days',
                'spend': 15000,
                'recommendation': 'Pause campaign or revise creative'
            },
            {
                'type': 'location',
                'id': 'location-1',
                'name': 'Garissa',
                'issue': 'CPL 3x above average',
                'spend': 25000,
                'leads': 5,
                'recommendation': 'Reduce budget by 50%'
            }
        ]
    
    def _generate_recommendations(self, start: datetime, end: datetime) -> List[Dict]:
        """Generate actionable recommendations."""
        return [
            {
                'id': str(uuid.uuid4()),
                'title': 'Pause underperforming Turkana campaign',
                'description': 'Campaign has spent KES 15,000 with zero leads. Recommend pausing and reallocating budget.',
                'category': 'budget',
                'priority': 'high',
                'estimated_impact': 'Save KES 15,000/week'
            },
            {
                'id': str(uuid.uuid4()),
                'title': 'Increase Instagram Reels budget',
                'description': 'Reels format showing 2x ROAS vs Feed. Recommend shifting 20% of Feed budget to Reels.',
                'category': 'optimization',
                'priority': 'medium',
                'estimated_impact': '+15% leads at same cost'
            },
            {
                'id': str(uuid.uuid4()),
                'title': 'Follow up on 12 site visit no-shows',
                'description': '12 leads booked visits but did not attend. Schedule follow-up calls.',
                'category': 'sales',
                'priority': 'high',
                'estimated_impact': 'Recover 3-4 potential deposits'
            }
        ]
    
    def _create_task_for_recommendation(self, recommendation: Dict) -> Dict:
        """Create task in REMS inbox."""
        from modules.rems.core.services.task_automation import REMSTaskCreator
        
        sla_hours = {
            'critical': 4,
            'high': 24,
            'medium': 48,
            'low': 72
        }.get(recommendation['priority'], 48)
        
        task_data = {
            'title': recommendation['title'],
            'description': recommendation['description'],
            'category': recommendation['category'],
            'priority': recommendation['priority'],
            'sla_hours': sla_hours,
            'due_at': timezone.now() + timedelta(hours=sla_hours),
            'created_by_ai': True,
            'source': 'weekly_ai_report'
        }
        
        # In production, would create actual task
        return task_data


# Celery Tasks
@shared_task
def generate_weekly_ai_report():
    """Weekly task to generate AI performance report."""
    generator = WeeklyReportGenerator()
    report = generator.generate_report()
    
    # Store report
    WeeklyPerformanceReport.objects.create(
        period_start=report['period']['start'],
        period_end=report['period']['end'],
        summary=report['performance_summary'],
        planned_vs_actual=report['planned_vs_actual'],
        underperformers=report['underperformers'],
        recommendations=report['recommendations'],
        tasks_created=len(report['tasks'])
    )
    
    return report


class WeeklyPerformanceReport(models.Model):
    """Stores weekly AI-generated performance reports."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    
    # Report sections
    summary = models.JSONField(default=dict)
    planned_vs_actual = models.JSONField(default=dict)
    underperformers = models.JSONField(default=list)
    recommendations = models.JSONField(default=list)
    
    # Tasks
    tasks_created = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'weekly_performance_reports'
        ordering = ['-created_at']


# Celery Beat Schedule
CELERY_BEAT_SCHEDULE_AI = {
    'generate-weekly-ai-report': {
        'task': 'modules.rems.core.services.ai_copilot.generate_weekly_ai_report',
        'schedule': crontab(day_of_week='monday', hour=9, minute=0),  # Every Monday 9 AM
    },
}









