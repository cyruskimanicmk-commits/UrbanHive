"""
Operational safeguards service for social publishing.
Handles idempotency, rate limiting, emergency stops, and takedown workflows.
"""
import hashlib
import json
import logging
import time
from typing import Dict, Optional, Tuple
from django.core.cache import cache
from django.utils import timezone
from django.db import transaction
from ..models.social_job import SocialJob
from ..models.audit import AuditEvent
from .state_machine import SocialJobStateMachine

logger = logging.getLogger(__name__)


class OperationalSafeguardsService:
    """
    Service for operational safety and reliability features.
    """

    # Emergency stop settings
    EMERGENCY_STOP_CACHE_KEY = 'social_publishing_emergency_stop'
    EMERGENCY_STOP_DURATION = 3600  # 1 hour default

    # Idempotency settings
    IDEMPOTENCY_CACHE_TTL = 86400  # 24 hours

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def check_idempotency(self, idempotency_key: str, operation: str,
                         user_id: str, ttl: int = None) -> Tuple[bool, str]:
        """
        Check if an operation with the given key has already been performed.
        Returns (is_duplicate, message)
        """
        if not ttl:
            ttl = self.IDEMPOTENCY_CACHE_TTL

        cache_key = f"idempotency_{operation}_{user_id}_{idempotency_key}"

        if cache.get(cache_key):
            return True, f"Operation {operation} with key {idempotency_key} already performed"

        # Mark as performed
        cache.set(cache_key, True, timeout=ttl)
        return False, "Operation can proceed"

    def generate_idempotency_key(self, operation_data: Dict) -> str:
        """Generate idempotency key from operation data."""
        # Create canonical representation
        canonical_data = json.dumps(operation_data, sort_keys=True)
        return hashlib.sha256(canonical_data.encode()).hexdigest()[:32]

    def check_emergency_stop(self) -> Tuple[bool, Optional[str]]:
        """
        Check if emergency stop is active.
        Returns (is_active, reason)
        """
        stop_data = cache.get(self.EMERGENCY_STOP_CACHE_KEY)
        if stop_data:
            return True, stop_data.get('reason', 'Emergency stop activated')
        return False, None

    def activate_emergency_stop(self, reason: str, duration: int = None,
                               activated_by: str = None) -> bool:
        """
        Activate emergency stop for all publishing operations.
        """
        if not duration:
            duration = self.EMERGENCY_STOP_DURATION

        stop_data = {
            'reason': reason,
            'activated_at': timezone.now().isoformat(),
            'activated_by': activated_by,
            'duration_seconds': duration,
            'expires_at': (timezone.now() + timezone.timedelta(seconds=duration)).isoformat()
        }

        cache.set(self.EMERGENCY_STOP_CACHE_KEY, stop_data, timeout=duration)

        # Create audit event
        AuditEvent.create_event(
            event_type='emergency_stop_activated',
            actor_id=activated_by,
            event_data=stop_data,
            category='security',
            severity='critical'
        )

        self.logger.critical(f"Emergency stop activated: {reason}")
        return True

    def deactivate_emergency_stop(self, deactivated_by: str = None) -> bool:
        """
        Deactivate emergency stop.
        """
        stop_data = cache.get(self.EMERGENCY_STOP_CACHE_KEY)
        if not stop_data:
            return False

        cache.delete(self.EMERGENCY_STOP_CACHE_KEY)

        # Create audit event
        AuditEvent.create_event(
            event_type='emergency_stop_deactivated',
            actor_id=deactivated_by,
            event_data={
                'previous_stop': stop_data,
                'deactivated_at': timezone.now().isoformat(),
                'deactivated_by': deactivated_by
            },
            category='security',
            severity='high'
        )

        self.logger.info("Emergency stop deactivated")
        return True

    def get_emergency_stop_status(self) -> Dict:
        """Get current emergency stop status."""
        stop_data = cache.get(self.EMERGENCY_STOP_CACHE_KEY)

        if stop_data:
            expires_at = stop_data.get('expires_at')
            if expires_at:
                # Check if still valid
                try:
                    expiry = timezone.datetime.fromisoformat(expires_at.replace('Z', '+00:00'))
                    if expiry <= timezone.now():
                        # Expired, remove it
                        cache.delete(self.EMERGENCY_STOP_CACHE_KEY)
                        stop_data = None
                except:
                    pass

        return {
            'active': stop_data is not None,
            'data': stop_data
        }

    def check_rate_limit(self, user_id: str, operation: str,
                        limit: int, window_seconds: int) -> Tuple[bool, Dict]:
        """
        Check rate limit for an operation.
        Returns (allowed, limit_info)
        """
        cache_key = f"rate_limit_{operation}_{user_id}"
        current_window = int(time.time() / window_seconds)

        window_key = f"{cache_key}_{current_window}"
        request_count = cache.get(window_key, 0)

        limit_info = {
            'current_count': request_count,
            'limit': limit,
            'window_seconds': window_seconds,
            'remaining': max(0, limit - request_count - 1),
            'reset_in_seconds': window_seconds - (int(time.time()) % window_seconds)
        }

        if request_count >= limit:
            return False, limit_info

        # Increment counter
        cache.set(window_key, request_count + 1, timeout=window_seconds * 2)
        limit_info['current_count'] = request_count + 1
        limit_info['remaining'] = max(0, limit - request_count - 1)

        return True, limit_info

    def check_platform_rate_limit(self, platform: str, account_id: str) -> Tuple[bool, Dict]:
        """
        Check platform-specific rate limits.
        """
        # Platform-specific limits (example values)
        platform_limits = {
            'x': {'requests': 300, 'window': 900},  # 300 per 15 min
            'facebook': {'requests': 200, 'window': 3600},  # 200 per hour
            'instagram': {'requests': 200, 'window': 3600},  # 200 per hour
            'tiktok': {'requests': 100, 'window': 86400},  # 100 per day
            'linkedin': {'requests': 100, 'window': 86400},  # 100 per day
        }

        limits = platform_limits.get(platform, {'requests': 100, 'window': 3600})
        return self.check_rate_limit(
            f"{platform}_{account_id}",
            f"platform_api_{platform}",
            limits['requests'],
            limits['window']
        )

    def validate_job_before_publish(self, social_job: SocialJob, user) -> Dict:
        """
        Comprehensive validation before allowing publish.
        Returns validation results.
        """
        results = {
            'can_publish': True,
            'blockers': [],
            'warnings': [],
            'checks_performed': []
        }

        # Check emergency stop
        emergency_active, emergency_reason = self.check_emergency_stop()
        if emergency_active:
            results['can_publish'] = False
            results['blockers'].append(f"Emergency stop active: {emergency_reason}")
        results['checks_performed'].append('emergency_stop')

        # Check job state
        if social_job.state != 'stepup_verified':
            results['can_publish'] = False
            results['blockers'].append(f"Job not in publishable state: {social_job.state}")
        results['checks_performed'].append('job_state')

        # Check step-up verification
        from .stepup_auth import StepUpAuthenticationService
        stepup_service = StepUpAuthenticationService()
        verification_status = stepup_service.get_verification_status(social_job)

        if not verification_status['has_valid_verification']:
            results['can_publish'] = False
            results['blockers'].append("Valid step-up verification required")
        results['checks_performed'].append('stepup_verification')

        # Check rate limits
        allowed, limit_info = self.check_platform_rate_limit(
            social_job.channel, social_job.target_account
        )
        if not allowed:
            results['can_publish'] = False
            results['blockers'].append(f"Platform rate limit exceeded: {limit_info['current_count']}/{limit_info['limit']}")
        results['checks_performed'].append('rate_limits')

        # Check content safety
        from .content_safety import ContentSafetyService
        safety_service = ContentSafetyService()
        safety_results = safety_service.validate_content(social_job)

        if not safety_results['is_safe']:
            results['can_publish'] = False
            results['blockers'].extend([issue['description'] for issue in safety_results['issues']])
        results['checks_performed'].append('content_safety')

        # Check business rules
        if not social_job.business_anchor_id:
            results['can_publish'] = False
            results['blockers'].append("Job must be anchored to business object")
        results['checks_performed'].append('business_rules')

        # Add warnings
        results['warnings'].extend([warning['description'] for warning in safety_results.get('warnings', [])])

        return results

    def initiate_takedown(self, social_job: SocialJob, user, reason: str) -> Dict:
        """
        Initiate takedown workflow for published content.
        """
        results = {
            'success': False,
            'platform_deleted': False,
            'internal_archived': False,
            'errors': []
        }

        try:
            with transaction.atomic():
                # Attempt platform deletion
                platform_deleted = self._delete_from_platform(social_job)

                # Archive internally
                social_job.state = 'rolled_back'
                social_job.save()

                # Create audit event
                AuditEvent.create_event(
                    event_type='content_takedown',
                    actor=user,
                    social_job=social_job,
                    event_data={
                        'reason': reason,
                        'platform_deleted': platform_deleted,
                        'takedown_initiated_at': timezone.now().isoformat()
                    },
                    category='security',
                    severity='high'
                )

                results['success'] = True
                results['platform_deleted'] = platform_deleted
                results['internal_archived'] = True

        except Exception as e:
            self.logger.error(f"Takedown failed for job {social_job.id}: {str(e)}")
            results['errors'].append(str(e))

        return results

    def _delete_from_platform(self, social_job: SocialJob) -> bool:
        """Attempt to delete content from the platform."""
        if not social_job.platform_post_id:
            return False

        try:
            # Get appropriate connector
            connector = self._get_platform_connector(social_job.channel, social_job.target_account)
            if connector:
                return connector.delete_post(social_job.platform_post_id)
        except Exception as e:
            self.logger.error(f"Platform deletion failed: {str(e)}")

        return False

    def _get_platform_connector(self, platform: str, account_id: str):
        """Get platform connector instance."""
        # Import connectors dynamically
        connector_map = {
            'x': ('x_connector', 'XConnector'),
            'facebook': ('facebook_connector', 'FacebookConnector'),
            'instagram': ('instagram_connector', 'InstagramConnector'),
            'tiktok': ('tiktok_connector', 'TikTokConnector'),
            'linkedin': ('linkedin_connector', 'LinkedInConnector'),
        }

        if platform not in connector_map:
            return None

        try:
            module_name, class_name = connector_map[platform]
            module = __import__(f'social_publishing.connectors.{module_name}', fromlist=[class_name])
            connector_class = getattr(module, class_name)
            return connector_class(account_id)
        except (ImportError, AttributeError) as e:
            self.logger.error(f"Failed to load connector for {platform}: {str(e)}")
            return None

    def get_system_health(self) -> Dict:
        """Get overall system health status."""
        health = {
            'status': 'healthy',
            'checks': {},
            'timestamp': timezone.now().isoformat()
        }

        # Check emergency stop
        emergency_active, _ = self.check_emergency_stop()
        health['checks']['emergency_stop'] = {
            'status': 'critical' if emergency_active else 'healthy',
            'active': emergency_active
        }

        # Check database connectivity (placeholder)
        health['checks']['database'] = {
            'status': 'healthy',  # Would check actual DB connection
            'response_time_ms': 10
        }

        # Check cache connectivity
        try:
            cache.set('health_check', 'ok', timeout=10)
            cache_value = cache.get('health_check')
            health['checks']['cache'] = {
                'status': 'healthy' if cache_value == 'ok' else 'degraded',
                'working': cache_value == 'ok'
            }
        except Exception as e:
            health['checks']['cache'] = {
                'status': 'unhealthy',
                'error': str(e)
            }

        # Overall status
        if any(check['status'] == 'critical' for check in health['checks'].values()):
            health['status'] = 'critical'
        elif any(check['status'] == 'unhealthy' for check in health['checks'].values()):
            health['status'] = 'unhealthy'
        elif any(check['status'] == 'degraded' for check in health['checks'].values()):
            health['status'] = 'degraded'

        return health

    def get_operational_metrics(self, hours: int = 24) -> Dict:
        """Get operational metrics for monitoring."""
        since_time = timezone.now() - timezone.timedelta(hours=hours)

        # Get metrics from audit events
        events = AuditEvent.objects.filter(
            occurred_at__gte=since_time
        ).values('event_type', 'category', 'severity')

        metrics = {
            'period_hours': hours,
            'total_events': len(events),
            'events_by_type': {},
            'events_by_category': {},
            'events_by_severity': {},
            'error_rate': 0,
            'avg_processing_time': 0  # Would calculate from actual timing data
        }

        # Count events by type/category/severity
        for event in events:
            # By type
            event_type = event['event_type']
            metrics['events_by_type'][event_type] = metrics['events_by_type'].get(event_type, 0) + 1

            # By category
            category = event['category']
            metrics['events_by_category'][category] = metrics['events_by_category'].get(category, 0) + 1

            # By severity
            severity = event['severity']
            metrics['events_by_severity'][severity] = metrics['events_by_severity'].get(severity, 0) + 1

        # Calculate error rate (events with severity high or critical)
        error_events = metrics['events_by_severity'].get('high', 0) + metrics['events_by_severity'].get('critical', 0)
        metrics['error_rate'] = (error_events / metrics['total_events']) * 100 if metrics['total_events'] > 0 else 0

        return metrics
