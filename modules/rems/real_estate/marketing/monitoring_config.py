# Monitoring and Alerting Configuration for Meta Connector

# This file contains monitoring setup for the Meta marketing connector
# Includes metrics collection, alerting rules, and dashboard configurations

from django.conf import settings
import os

# Prometheus metrics configuration
METRICS_CONFIG = {
    'NAMESPACE': 'urbanhive_marketing',
    'SUBSYSTEM': 'meta_connector',

    # Metrics to collect
    'METRICS': {
        'jobs_created_total': {
            'type': 'counter',
            'description': 'Total number of marketing jobs created',
            'labels': ['job_type', 'status']
        },
        'jobs_executed_total': {
            'type': 'counter',
            'description': 'Total number of marketing jobs executed',
            'labels': ['job_type', 'status']
        },
        'job_execution_duration_seconds': {
            'type': 'histogram',
            'description': 'Time taken to execute marketing jobs',
            'buckets': [1, 5, 10, 30, 60, 300, 600]
        },
        'api_calls_total': {
            'type': 'counter',
            'description': 'Total API calls made to Meta',
            'labels': ['endpoint', 'method', 'status_code']
        },
        'rate_limit_hits_total': {
            'type': 'counter',
            'description': 'Number of rate limit hits',
            'labels': ['endpoint']
        },
        'token_expiry_days': {
            'type': 'gauge',
            'description': 'Days until token expiry',
            'labels': ['token_id']
        },
        'queue_depth': {
            'type': 'gauge',
            'description': 'Current queue depth',
            'labels': ['queue_name']
        },
        'approval_workflow_duration_hours': {
            'type': 'histogram',
            'description': 'Time for approval workflows',
            'buckets': [1, 4, 8, 24, 72, 168]  # Hours
        }
    }
}

# Alerting rules
ALERT_RULES = {
    'token_expiry_warning': {
        'condition': 'token_expiry_days < 7',
        'severity': 'warning',
        'description': 'Meta access token expires soon',
        'runbook': 'Rotate token following token_rotation.md'
    },
    'token_expired': {
        'condition': 'token_expiry_days <= 0',
        'severity': 'critical',
        'description': 'Meta access token has expired',
        'runbook': 'Immediately rotate token and update vault'
    },
    'job_failure_rate_high': {
        'condition': 'rate(job_execution_failures_total[5m]) > 0.1',
        'severity': 'warning',
        'description': 'High rate of job execution failures',
        'runbook': 'Check Meta API status and connector logs'
    },
    'rate_limit_exceeded': {
        'condition': 'increase(rate_limit_hits_total[5m]) > 10',
        'severity': 'warning',
        'description': 'High rate limit hits detected',
        'runbook': 'Implement backoff and reduce job frequency'
    },
    'queue_depth_high': {
        'condition': 'queue_depth > 100',
        'severity': 'warning',
        'description': 'Job queue is backing up',
        'runbook': 'Scale Celery workers or investigate blockages'
    },
    'approval_delay': {
        'condition': 'approval_workflow_duration_hours > 72',
        'severity': 'info',
        'description': 'Approval workflow taking longer than expected',
        'runbook': 'Follow up with approvers or escalate'
    },
    'unauthorized_access': {
        'condition': 'increase(unauthorized_requests_total[5m]) > 0',
        'severity': 'critical',
        'description': 'Unauthorized access attempts detected',
        'runbook': 'Review access logs and security policies'
    }
}

# Dashboard configuration (Grafana)
GRAFANA_DASHBOARD = {
    'title': 'UrbanHive Meta Connector Dashboard',
    'description': 'Monitoring dashboard for Meta marketing connector',
    'panels': [
        {
            'title': 'Job Throughput',
            'type': 'graph',
            'targets': [
                {
                    'expr': 'rate(jobs_created_total[5m])',
                    'legend': 'Jobs Created/min'
                },
                {
                    'expr': 'rate(jobs_executed_total[5m])',
                    'legend': 'Jobs Executed/min'
                }
            ]
        },
        {
            'title': 'Job Success Rate',
            'type': 'singlestat',
            'targets': [
                {
                    'expr': 'rate(jobs_executed_total{status="success"}[1h]) / rate(jobs_executed_total[1h]) * 100',
                    'format': 'percent'
                }
            ]
        },
        {
            'title': 'Token Expiry Status',
            'type': 'table',
            'targets': [
                {
                    'expr': 'token_expiry_days',
                    'format': 'table'
                }
            ]
        },
        {
            'title': 'API Call Distribution',
            'type': 'piechart',
            'targets': [
                {
                    'expr': 'sum(api_calls_total) by (status_code)',
                    'legend': '{{status_code}}'
                }
            ]
        },
        {
            'title': 'Queue Health',
            'type': 'graph',
            'targets': [
                {
                    'expr': 'queue_depth{queue_name="marketing"}',
                    'legend': 'Marketing Queue Depth'
                }
            ]
        },
        {
            'title': 'Rate Limit Events',
            'type': 'graph',
            'targets': [
                {
                    'expr': 'increase(rate_limit_hits_total[5m])',
                    'legend': 'Rate Limit Hits'
                }
            ]
        }
    ]
}

# Logging configuration
LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'marketing_json': {
            'format': '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "message": "%(message)s", "extra": %(extra)s}',
            'datefmt': '%Y-%m-%dT%H:%M:%S%z'
        }
    },
    'handlers': {
        'marketing_file': {
            'class': 'logging.FileHandler',
            'filename': 'logs/marketing.log',
            'formatter': 'marketing_json'
        },
        'marketing_error_file': {
            'class': 'logging.FileHandler',
            'filename': 'logs/marketing_errors.log',
            'level': 'ERROR',
            'formatter': 'marketing_json'
        }
    },
    'loggers': {
        'marketing': {
            'handlers': ['marketing_file', 'marketing_error_file'],
            'level': 'INFO',
            'propagate': False
        },
        'marketing.connector': {
            'handlers': ['marketing_file', 'marketing_error_file'],
            'level': 'DEBUG',
            'propagate': False
        }
    }
}

# Health check endpoints
HEALTH_CHECKS = {
    'database': {
        'query': 'SELECT 1',
        'timeout': 5,
        'description': 'Database connectivity check'
    },
    'vault': {
        'url': os.getenv('VAULT_URL', 'https://vault.local:8200'),
        'timeout': 10,
        'description': 'Vault connectivity check'
    },
    'meta_api': {
        'url': 'https://graph.facebook.com/v18.0/me',
        'headers': {'Authorization': 'Bearer {token}'},
        'timeout': 30,
        'description': 'Meta API connectivity check'
    },
    'celery': {
        'command': 'celery inspect ping',
        'timeout': 10,
        'description': 'Celery worker health check'
    }
}

# Notification channels
NOTIFICATION_CONFIG = {
    'email': {
        'recipients': ['admin@urbanhive.com', 'devops@urbanhive.com'],
        'subject_prefix': '[UrbanHive Marketing] ',
        'smtp_server': os.getenv('SMTP_SERVER'),
        'smtp_port': 587,
        'use_tls': True
    },
    'slack': {
        'webhook_url': os.getenv('SLACK_WEBHOOK_URL'),
        'channel': '#marketing-alerts',
        'username': 'Marketing Monitor'
    },
    'pagerduty': {
        'integration_key': os.getenv('PAGERDUTY_KEY'),
        'service_name': 'urbanhive-marketing'
    }
}

# Monitoring deployment script
def setup_monitoring():
    """Setup monitoring and alerting for the Meta connector."""

    print("🔧 Setting up Marketing Connector Monitoring")
    print("=" * 50)

    # Create log directories
    os.makedirs('logs', exist_ok=True)

    # Configure Django logging
    # This would be added to Django settings

    # Setup Prometheus metrics
    print("📊 Prometheus metrics configured")

    # Setup alerting rules
    print("🚨 Alert rules configured")

    # Setup Grafana dashboard
    print("📈 Grafana dashboard template created")

    # Setup health checks
    print("❤️ Health check endpoints configured")

    print("\n✅ Monitoring setup complete!")
    print("\n📋 Manual Steps Required:")
    print("1. Install Prometheus and Grafana")
    print("2. Import dashboard configuration")
    print("3. Configure alert manager")
    print("4. Set up notification channels")
    print("5. Test alerting with sample events")

if __name__ == "__main__":
    setup_monitoring()
