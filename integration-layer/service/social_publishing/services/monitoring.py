"""
Monitoring, alerting, and integrity reporting service.
Provides real-time monitoring, automated alerts, and integrity verification.
"""
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from django.core.cache import cache
from django.utils import timezone
from django.db.models import Count, Avg, Sum, Q
from ..models.audit import AuditEvent, AuditAlert
from ..models.ai_ledger import AIActionLedger, AIUsageMetrics
from ..models.social_job import SocialJob
from ..models.approval import ApprovalRequest
from .operational_safeguards import OperationalSafeguardsService

logger = logging.getLogger(__name__)


class MonitoringService:
    """
    Service for monitoring system health, generating alerts, and integrity reporting.
    """

    # Alert thresholds
    HIGH_RISK_JOB_THRESHOLD = 80
    FAILED_PUBLISH_THRESHOLD = 10  # per hour
    RATE_LIMIT_HIT_THRESHOLD = 50  # per hour
    AI_ABUSE_THRESHOLD = 1000  # requests per hour per user
    SECURITY_EVENT_THRESHOLD = 5  # per hour

    # Integrity check intervals
    INTEGRITY_CHECK_INTERVAL = 3600  # 1 hour
    ALERT_ESCALATION_INTERVAL = 1800  # 30 minutes

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.operational_service = OperationalSafeguardsService()

    def get_system_dashboard(self) -> Dict:
        """
        Get comprehensive system dashboard data for administrators.
        """
        now = timezone.now()
        last_hour = now - timedelta(hours=1)
        last_24h = now - timedelta(hours=24)
        last_7d = now - timedelta(days=7)

        dashboard = {
            'timestamp': now.isoformat(),
            'periods': {
                '1h': {'start': last_hour.isoformat(), 'end': now.isoformat()},
                '24h': {'start': last_24h.isoformat(), 'end': now.isoformat()},
                '7d': {'start': last_7d.isoformat(), 'end': now.isoformat()}
            },
            'health': self.operational_service.get_system_health(),
            'metrics': {},
            'alerts': {},
            'integrity': {}
        }

        # Job metrics
        dashboard['metrics']['jobs'] = self._get_job_metrics(last_hour, last_24h, last_7d)

        # User activity metrics
        dashboard['metrics']['users'] = self._get_user_activity_metrics(last_hour, last_24h)

        # Platform metrics
        dashboard['metrics']['platforms'] = self._get_platform_metrics(last_hour, last_24h)

        # AI usage metrics
        dashboard['metrics']['ai'] = self._get_ai_metrics(last_hour, last_24h)

        # Security metrics
        dashboard['metrics']['security'] = self._get_security_metrics(last_hour, last_24h)

        # Active alerts
        dashboard['alerts'] = self._get_active_alerts()

        # Integrity status
        dashboard['integrity'] = self._run_integrity_checks()

        return dashboard

    def _get_job_metrics(self, last_hour: datetime, last_24h: datetime,
                        last_7d: datetime) -> Dict:
        """Get job-related metrics."""
        return {
            'created': {
                '1h': SocialJob.objects.filter(created_at__gte=last_hour).count(),
                '24h': SocialJob.objects.filter(created_at__gte=last_24h).count(),
                '7d': SocialJob.objects.filter(created_at__gte=last_7d).count()
            },
            'published': {
                '1h': SocialJob.objects.filter(published_at__gte=last_hour).count(),
                '24h': SocialJob.objects.filter(published_at__gte=last_24h).count(),
                '7d': SocialJob.objects.filter(published_at__gte=last_7d).count()
            },
            'failed': {
                '1h': SocialJob.objects.filter(state='failed', updated_at__gte=last_hour).count(),
                '24h': SocialJob.objects.filter(state='failed', updated_at__gte=last_24h).count()
            },
            'by_state': self._get_jobs_by_state(),
            'by_channel': self._get_jobs_by_channel(last_24h),
            'high_risk': SocialJob.objects.filter(risk_score__gte=self.HIGH_RISK_JOB_THRESHOLD).count(),
            'avg_risk_score': SocialJob.objects.aggregate(avg=Avg('risk_score'))['avg'] or 0
        }

    def _get_user_activity_metrics(self, last_hour: datetime, last_24h: datetime) -> Dict:
        """Get user activity metrics."""
        return {
            'active_users': {
                '1h': AuditEvent.objects.filter(occurred_at__gte=last_hour).values('actor').distinct().count(),
                '24h': AuditEvent.objects.filter(occurred_at__gte=last_24h).values('actor').distinct().count()
            },
            'top_users_by_activity': self._get_top_users_by_activity(last_24h),
            'approval_backlog': ApprovalRequest.objects.filter(
                status='pending',
                requested_at__gte=last_24h
            ).count()
        }

    def _get_platform_metrics(self, last_hour: datetime, last_24h: datetime) -> Dict:
        """Get platform-specific metrics."""
        platforms = ['x', 'facebook', 'instagram', 'tiktok', 'linkedin']

        metrics = {}
        for platform in platforms:
            platform_jobs = SocialJob.objects.filter(channel=platform)
            metrics[platform] = {
                'total_jobs': platform_jobs.count(),
                'published_24h': platform_jobs.filter(published_at__gte=last_24h).count(),
                'failed_1h': platform_jobs.filter(
                    state='failed',
                    updated_at__gte=last_hour
                ).count(),
                'success_rate': self._calculate_success_rate(platform, last_24h)
            }

        return metrics

    def _get_ai_metrics(self, last_hour: datetime, last_24h: datetime) -> Dict:
        """Get AI usage metrics."""
        return {
            'requests': {
                '1h': AIActionLedger.objects.filter(requested_at__gte=last_hour).count(),
                '24h': AIActionLedger.objects.filter(requested_at__gte=last_24h).count()
            },
            'by_tier': self._get_ai_usage_by_tier(last_24h),
            'acceptance_rate': self._calculate_ai_acceptance_rate(last_24h),
            'top_users': self._get_top_ai_users(last_24h),
            'cost_estimate': AIActionLedger.objects.filter(
                requested_at__gte=last_24h
            ).aggregate(total=Sum('token_count'))['total'] or 0
        }

    def _get_security_metrics(self, last_hour: datetime, last_24h: datetime) -> Dict:
        """Get security-related metrics."""
        return {
            'failed_stepups': AuditEvent.objects.filter(
                event_type__icontains='stepup',
                event_data__contains='failed',
                occurred_at__gte=last_hour
            ).count(),
            'emergency_stops': AuditEvent.objects.filter(
                event_type__icontains='emergency_stop',
                occurred_at__gte=last_24h
            ).count(),
            'suspicious_exports': AuditEvent.objects.filter(
                event_type__icontains='export',
                occurred_at__gte=last_hour
            ).count(),
            'rate_limit_hits': AuditEvent.objects.filter(
                event_type__icontains='rate_limit',
                occurred_at__gte=last_hour
            ).count()
        }

    def _get_jobs_by_state(self) -> Dict:
        """Get job count by state."""
        states = SocialJob.objects.values('state').annotate(count=Count('state'))
        return {item['state']: item['count'] for item in states}

    def _get_jobs_by_channel(self, since: datetime) -> Dict:
        """Get job count by channel."""
        channels = SocialJob.objects.filter(created_at__gte=since).values('channel').annotate(count=Count('channel'))
        return {item['channel']: item['count'] for item in channels}

    def _calculate_success_rate(self, platform: str, since: datetime) -> float:
        """Calculate success rate for a platform."""
        jobs = SocialJob.objects.filter(channel=platform, created_at__gte=since)
        if not jobs:
            return 0.0

        successful = jobs.filter(state='published').count()
        return (successful / jobs.count()) * 100

    def _get_top_users_by_activity(self, since: datetime, limit: int = 10) -> List[Dict]:
        """Get top users by activity."""
        users = AuditEvent.objects.filter(occurred_at__gte=since).values('actor').annotate(
            activity_count=Count('actor')
        ).order_by('-activity_count')[:limit]

        return [
            {'user_id': str(user['actor']), 'activity_count': user['activity_count']}
            for user in users
        ]

    def _get_ai_usage_by_tier(self, since: datetime) -> Dict:
        """Get AI usage by tier."""
        tiers = AIActionLedger.objects.filter(requested_at__gte=since).values('tier').annotate(
            count=Count('tier')
        )
        return {item['tier']: item['count'] for item in tiers}

    def _calculate_ai_acceptance_rate(self, since: datetime) -> float:
        """Calculate AI suggestion acceptance rate."""
        suggestions = AIActionLedger.objects.filter(
            requested_at__gte=since,
            action_type__in=['suggest_edit', 'generate_variants', 'draft_copy']
        ).exclude(user_accepted=None)

        if not suggestions:
            return 0.0

        accepted = suggestions.filter(user_accepted=True).count()
        return (accepted / suggestions.count()) * 100

    def _get_top_ai_users(self, since: datetime, limit: int = 5) -> List[Dict]:
        """Get top AI users."""
        users = AIActionLedger.objects.filter(requested_at__gte=since).values('requested_by').annotate(
            request_count=Count('requested_by')
        ).order_by('-request_count')[:limit]

        return [
            {'user_id': str(user['requested_by']), 'request_count': user['request_count']}
            for user in users
        ]

    def _get_active_alerts(self) -> Dict:
        """Get active alerts."""
        alerts = AuditAlert.objects.filter(status__in=['new', 'investigating'])

        return {
            'total': alerts.count(),
            'by_severity': {
                'critical': alerts.filter(severity='critical').count(),
                'high': alerts.filter(severity='high').count(),
                'medium': alerts.filter(severity='medium').count(),
                'low': alerts.filter(severity='low').count()
            },
            'by_type': self._group_alerts_by_type(alerts),
            'recent': [
                {
                    'id': str(alert.id),
                    'type': alert.alert_type,
                    'title': alert.title,
                    'severity': alert.severity,
                    'detected_at': alert.detected_at.isoformat()
                }
                for alert in alerts.order_by('-detected_at')[:5]
            ]
        }

    def _group_alerts_by_type(self, alerts) -> Dict:
        """Group alerts by type."""
        types = alerts.values('alert_type').annotate(count=Count('alert_type'))
        return {item['alert_type']: item['count'] for item in types}

    def _run_integrity_checks(self) -> Dict:
        """Run system integrity checks."""
        checks = {
            'last_run': timezone.now().isoformat(),
            'results': {},
            'overall_status': 'healthy'
        }

        # Check for orphaned records
        checks['results']['orphaned_jobs'] = self._check_orphaned_jobs()
        checks['results']['orphaned_reviews'] = self._check_orphaned_reviews()
        checks['results']['orphaned_approvals'] = self._check_orphaned_approvals()

        # Check audit trail integrity
        checks['results']['audit_integrity'] = self._check_audit_integrity()

        # Check AI ledger integrity
        checks['results']['ai_ledger_integrity'] = self._check_ai_ledger_integrity()

        # Determine overall status
        failed_checks = [k for k, v in checks['results'].items() if not v.get('passed', True)]
        if failed_checks:
            checks['overall_status'] = 'critical' if len(failed_checks) > 2 else 'warning'

        return checks

    def _check_orphaned_jobs(self) -> Dict:
        """Check for jobs without required relationships."""
        # Jobs without creators
        orphaned = SocialJob.objects.filter(created_by__isnull=True).count()

        return {
            'passed': orphaned == 0,
            'orphaned_count': orphaned,
            'message': f'Found {orphaned} jobs without creators' if orphaned > 0 else 'All jobs have creators'
        }

    def _check_orphaned_reviews(self) -> Dict:
        """Check for reviews without associated jobs."""
        orphaned = SocialJobReview.objects.filter(social_job__isnull=True).count()

        return {
            'passed': orphaned == 0,
            'orphaned_count': orphaned,
            'message': f'Found {orphaned} reviews without jobs' if orphaned > 0 else 'All reviews have jobs'
        }

    def _check_orphaned_approvals(self) -> Dict:
        """Check for approvals without associated jobs."""
        orphaned = ApprovalRequest.objects.filter(social_job__isnull=True).count()

        return {
            'passed': orphaned == 0,
            'orphaned_count': orphaned,
            'message': f'Found {orphaned} approvals without jobs' if orphaned > 0 else 'All approvals have jobs'
        }

    def _check_audit_integrity(self) -> Dict:
        """Check audit trail integrity."""
        # Check for events without signatures (simplified)
        unsigned_events = AuditEvent.objects.filter(signature='').count()

        # Check for events with invalid hashes (simplified)
        # In real implementation, would recalculate and compare hashes

        return {
            'passed': unsigned_events == 0,
            'unsigned_events': unsigned_events,
            'message': f'Found {unsigned_events} unsigned audit events' if unsigned_events > 0 else 'All audit events signed'
        }

    def _check_ai_ledger_integrity(self) -> Dict:
        """Check AI ledger integrity."""
        # Check for ledger entries without signatures
        unsigned_entries = AIActionLedger.objects.filter(signature='').count()

        return {
            'passed': unsigned_entries == 0,
            'unsigned_entries': unsigned_entries,
            'message': f'Found {unsigned_entries} unsigned AI ledger entries' if unsigned_entries > 0 else 'All AI ledger entries signed'
        }

    def check_and_generate_alerts(self) -> List[AuditAlert]:
        """
        Check system metrics and generate alerts if thresholds are exceeded.
        Returns list of generated alerts.
        """
        alerts = []
        now = timezone.now()
        last_hour = now - timedelta(hours=1)
        last_24h = now - timedelta(hours=24)

        # Check for high failure rates
        failed_jobs = SocialJob.objects.filter(
            state='failed',
            updated_at__gte=last_hour
        ).count()

        if failed_jobs >= self.FAILED_PUBLISH_THRESHOLD:
            alert = AuditAlert.objects.create(
                alert_type='performance',
                title=f'High Job Failure Rate: {failed_jobs} failures in last hour',
                description=f'Job failure rate has exceeded threshold ({self.FAILED_PUBLISH_THRESHOLD})',
                severity='high',
                alert_data={
                    'failure_count': failed_jobs,
                    'threshold': self.FAILED_PUBLISH_THRESHOLD,
                    'time_period': '1_hour'
                }
            )
            alerts.append(alert)

        # Check for unusual publishing spikes
        published_jobs = SocialJob.objects.filter(published_at__gte=last_hour).count()
        avg_published = SocialJob.objects.filter(
            published_at__gte=last_24h
        ).count() / 24  # Average per hour

        if published_jobs > avg_published * 3:  # 3x normal rate
            alert = AuditAlert.objects.create(
                alert_type='anomaly',
                title=f'Unusual Publishing Spike: {published_jobs} jobs published',
                description=f'Publishing rate is 3x the 24-hour average',
                severity='medium',
                alert_data={
                    'published_count': published_jobs,
                    'avg_hourly_rate': avg_published,
                    'multiplier': published_jobs / avg_published if avg_published > 0 else 0
                }
            )
            alerts.append(alert)

        # Check for AI abuse
        ai_requests = AIActionLedger.objects.filter(requested_at__gte=last_hour).values('requested_by').annotate(
            count=Count('requested_by')
        ).filter(count__gte=self.AI_ABUSE_THRESHOLD)

        for abuser in ai_requests:
            alert = AuditAlert.objects.create(
                alert_type='security_event',
                title=f'Potential AI Abuse: User {abuser["requested_by"]} made {abuser["count"]} requests',
                description=f'User exceeded AI request threshold ({self.AI_ABUSE_THRESHOLD}) in one hour',
                severity='high',
                alert_data={
                    'user_id': str(abuser['requested_by']),
                    'request_count': abuser['count'],
                    'threshold': self.AI_ABUSE_THRESHOLD
                }
            )
            alerts.append(alert)

        # Check for security events
        security_events = AuditEvent.objects.filter(
            category='security',
            occurred_at__gte=last_hour
        ).count()

        if security_events >= self.SECURITY_EVENT_THRESHOLD:
            alert = AuditAlert.objects.create(
                alert_type='security_event',
                title=f'High Security Event Rate: {security_events} events in last hour',
                description=f'Security event rate has exceeded threshold ({self.SECURITY_EVENT_THRESHOLD})',
                severity='critical',
                alert_data={
                    'event_count': security_events,
                    'threshold': self.SECURITY_EVENT_THRESHOLD
                }
            )
            alerts.append(alert)

        # Check for out-of-hours publishing
        out_of_hours_jobs = self._check_out_of_hours_publishing(last_hour)
        if out_of_hours_jobs:
            alert = AuditAlert.objects.create(
                alert_type='anomaly',
                title=f'Out-of-Hours Publishing: {len(out_of_hours_jobs)} jobs',
                description='Jobs published outside normal business hours',
                severity='low',
                alert_data={
                    'job_count': len(out_of_hours_jobs),
                    'jobs': [{'id': str(job.id), 'published_at': job.published_at.isoformat()} for job in out_of_hours_jobs[:5]]
                }
            )
            alerts.append(alert)

        return alerts

    def _check_out_of_hours_publishing(self, since: datetime) -> List[SocialJob]:
        """Check for jobs published outside business hours (9 AM - 6 PM)."""
        # This is a simplified check - would need timezone awareness
        out_of_hours = []

        jobs = SocialJob.objects.filter(published_at__gte=since)
        for job in jobs:
            if job.published_at:
                hour = job.published_at.hour
                if hour < 9 or hour > 18:  # Outside 9 AM - 6 PM
                    out_of_hours.append(job)

        return out_of_hours

    def generate_weekly_report(self) -> Dict:
        """Generate comprehensive weekly report for administrators."""
        now = timezone.now()
        week_start = now - timedelta(days=7)

        report = {
            'report_period': {
                'start': week_start.isoformat(),
                'end': now.isoformat()
            },
            'summary': {},
            'metrics': {},
            'recommendations': [],
            'generated_at': now.isoformat()
        }

        # Overall summary
        total_jobs = SocialJob.objects.filter(created_at__gte=week_start).count()
        published_jobs = SocialJob.objects.filter(published_at__gte=week_start).count()
        success_rate = (published_jobs / total_jobs * 100) if total_jobs > 0 else 0

        report['summary'] = {
            'total_jobs': total_jobs,
            'published_jobs': published_jobs,
            'success_rate': round(success_rate, 2),
            'active_users': AuditEvent.objects.filter(occurred_at__gte=week_start).values('actor').distinct().count(),
            'total_alerts': AuditAlert.objects.filter(detected_at__gte=week_start).count()
        }

        # Detailed metrics
        report['metrics'] = {
            'jobs_by_channel': self._get_jobs_by_channel(week_start),
            'ai_usage': self._get_ai_metrics(week_start, now),
            'approval_times': self._calculate_avg_approval_times(week_start),
            'top_performing_users': self._get_top_users_by_activity(week_start, 10)
        }

        # Generate recommendations
        report['recommendations'] = self._generate_recommendations(report)

        return report

    def _calculate_avg_approval_times(self, since: datetime) -> Dict:
        """Calculate average approval processing times."""
        approvals = ApprovalRequest.objects.filter(
            completed_at__isnull=False,
            requested_at__gte=since
        )

        if not approvals:
            return {'average_seconds': 0, 'count': 0}

        total_time = sum(
            (approval.completed_at - approval.requested_at).total_seconds()
            for approval in approvals
        )

        return {
            'average_seconds': total_time / len(approvals),
            'count': len(approvals)
        }

    def _generate_recommendations(self, report: Dict) -> List[str]:
        """Generate recommendations based on report data."""
        recommendations = []

        success_rate = report['summary']['success_rate']
        if success_rate < 80:
            recommendations.append(f"Success rate ({success_rate}%) is below target. Review failure patterns.")

        ai_usage = report['metrics']['ai_usage']
        if ai_usage.get('acceptance_rate', 0) < 50:
            recommendations.append("AI suggestion acceptance rate is low. Consider improving AI quality or user training.")

        approval_time = report['metrics']['approval_times']
        if approval_time.get('average_seconds', 0) > 3600:  # 1 hour
            recommendations.append("Average approval time is high. Consider streamlining approval workflows.")

        return recommendations

    def get_alert_summary(self, days: int = 7) -> Dict:
        """Get summary of alerts over the specified period."""
        since = timezone.now() - timedelta(days=days)

        alerts = AuditAlert.objects.filter(detected_at__gte=since)

        return {
            'total_alerts': alerts.count(),
            'by_status': self._group_alerts_by_status(alerts),
            'by_severity': self._group_alerts_by_severity(alerts),
            'by_type': self._group_alerts_by_type(alerts),
            'resolution_rate': self._calculate_resolution_rate(alerts),
            'avg_resolution_time': self._calculate_avg_resolution_time(alerts)
        }

    def _group_alerts_by_status(self, alerts) -> Dict:
        """Group alerts by status."""
        statuses = alerts.values('status').annotate(count=Count('status'))
        return {item['status']: item['count'] for item in statuses}

    def _group_alerts_by_severity(self, alerts) -> Dict:
        """Group alerts by severity."""
        severities = alerts.values('severity').annotate(count=Count('severity'))
        return {item['severity']: item['count'] for item in severities}

    def _calculate_resolution_rate(self, alerts) -> float:
        """Calculate alert resolution rate."""
        total = alerts.count()
        if total == 0:
            return 100.0

        resolved = alerts.filter(status='resolved').count()
        return (resolved / total) * 100

    def _calculate_avg_resolution_time(self, alerts) -> Optional[float]:
        """Calculate average alert resolution time."""
        resolved_alerts = alerts.filter(status='resolved', resolved_at__isnull=False)

        if not resolved_alerts:
            return None

        total_time = sum(
            (alert.resolved_at - alert.detected_at).total_seconds()
            for alert in resolved_alerts
        )

        return total_time / len(resolved_alerts)
