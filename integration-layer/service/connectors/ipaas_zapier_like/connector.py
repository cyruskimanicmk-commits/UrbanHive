"""
Zapier-like iPaaS Connector Reference Implementation.

This connector demonstrates how to integrate with workflow automation tools like Zapier,
Power Automate, Make, etc. It receives webhook triggers and executes UrbanHive commands.
"""
import json
import logging
import requests
from typing import Dict, Any, Optional
from django.conf import settings
from django.utils import timezone
from datetime import timedelta

from integration_layer.core.models.integrations import (
    ConnectorConfig,
    WebhookDeliveryAttempt,
    IntegrationAuditEvent,
    ApprovalJob,
    IdempotencyKey
)

logger = logging.getLogger(__name__)


class ZapierLikeConnector:
    """
    Reference implementation for iPaaS connectors (Zone 1: Productivity Automation).

    Handles:
    - Webhook triggers from automation platforms
    - Command execution on UrbanHive
    - Retry logic with exponential backoff
    - Dead letter queue for failed deliveries
    """

    def __init__(self, connector_config: ConnectorConfig):
        self.connector = connector_config
        self.max_retries = 3
        self.base_retry_delay = 60  # seconds

    def handle_webhook_trigger(self, payload: Dict[str, Any], headers: Dict[str, str]) -> Dict[str, Any]:
        """
        Handle incoming webhook from iPaaS platform.

        Args:
            payload: Webhook payload from automation tool
            headers: HTTP headers including signature

        Returns:
            Response dict with status and correlation ID
        """
        correlation_id = payload.get('correlation_id')

        try:
            # Validate signature
            if not self._validate_signature(payload, headers):
                self._log_audit_event(
                    'webhook_delivery',
                    'error',
                    f'Invalid signature for webhook trigger',
                    {'correlation_id': correlation_id}
                )
                return {'status': 'error', 'message': 'Invalid signature'}

            # Check idempotency
            idempotency_key = payload.get('idempotency_key')
            if idempotency_key and self._is_duplicate_request(idempotency_key):
                return {'status': 'accepted', 'message': 'Duplicate request ignored'}

            # Validate permissions and scopes
            if not self._validate_permissions(payload):
                self._log_audit_event(
                    'permission_check',
                    'error',
                    f'Permission denied for webhook action',
                    {'correlation_id': correlation_id, 'action': payload.get('action')}
                )
                return {'status': 'error', 'message': 'Permission denied'}

            # Execute the action
            result = self._execute_action(payload)

            # Log success
            self._log_audit_event(
                'webhook_delivery',
                'info',
                f'Successfully processed webhook trigger: {payload.get("action")}',
                {'correlation_id': correlation_id, 'result': result}
            )

            return {'status': 'success', 'correlation_id': correlation_id, 'result': result}

        except Exception as e:
            logger.error(f"Webhook processing failed: {e}", exc_info=True)
            self._log_audit_event(
                'webhook_delivery',
                'error',
                f'Webhook processing failed: {str(e)}',
                {'correlation_id': correlation_id}
            )
            return {'status': 'error', 'message': str(e)}

    def _validate_signature(self, payload: Dict[str, Any], headers: Dict[str, str]) -> bool:
        """
        Validate webhook signature.

        In production, this would verify HMAC signature against stored secret.
        """
        # Placeholder implementation
        signature = headers.get('X-Signature')
        if not signature:
            return False

        # Verify against stored secret in vault
        # secret = vault.get_secret(self.connector.secrets.get(secret_type='webhook_secret').vault_reference)
        # expected_signature = hmac.new(secret, json.dumps(payload).encode(), hashlib.sha256).hexdigest()
        # return hmac.compare_digest(signature, expected_signature)

        return True  # Placeholder

    def _is_duplicate_request(self, idempotency_key: str) -> bool:
        """Check if request is duplicate."""
        return IdempotencyKey.objects.filter(
            key=idempotency_key,
            connector=self.connector,
            status='active',
            expires_at__gt=timezone.now()
        ).exists()

    def _validate_permissions(self, payload: Dict[str, Any]) -> bool:
        """
        Validate that connector has permissions for the requested action.
        """
        action = payload.get('action')

        # Check if action is allowed for Zone 1
        zone1_allowed_actions = [
            'create_lead_draft',
            'update_crm_note',
            'create_task',
            'notify_user',
            'generate_report'
        ]

        if action not in zone1_allowed_actions:
            return False

        # Check scopes
        required_scopes = self._get_required_scopes(action)
        connector_scopes = set(self.connector.scopes)

        return required_scopes.issubset(connector_scopes)

    def _get_required_scopes(self, action: str) -> set:
        """Get required scopes for an action."""
        scope_map = {
            'create_lead_draft': {'write:drafts', 'read:leads'},
            'update_crm_note': {'write:drafts', 'read:leads'},
            'create_task': {'write:drafts'},
            'notify_user': {'write:operations'},
            'generate_report': {'read:leads', 'read:listings'}
        }
        return scope_map.get(action, set())

    def _execute_action(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the requested action.
        """
        action = payload.get('action')
        data = payload.get('data', {})

        if action == 'create_lead_draft':
            return self._create_lead_draft(data)
        elif action == 'update_crm_note':
            return self._update_crm_note(data)
        elif action == 'create_task':
            return self._create_task(data)
        elif action == 'notify_user':
            return self._notify_user(data)
        elif action == 'generate_report':
            return self._generate_report(data)
        else:
            raise ValueError(f"Unsupported action: {action}")

    def _create_lead_draft(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a lead draft requiring approval."""
        # Create approval job
        job = ApprovalJob.objects.create(
            connector=self.connector,
            approval_type='lead_creation',
            title=f"Lead Draft: {data.get('name', 'Unknown')}",
            description=f"Automated lead creation from iPaaS trigger",
            request_data=data,
            idempotency_key=data.get('idempotency_key'),
            required_approvers=['sales_manager'],  # Configurable
            expires_at=timezone.now() + timedelta(days=7)
        )

        return {
            'job_id': str(job.id),
            'status': 'pending_approval',
            'message': 'Lead draft created and submitted for approval'
        }

    def _update_crm_note(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update CRM note (direct action if within scope)."""
        # Implement direct CRM note update
        # This would call the internal CRM service
        return {
            'status': 'completed',
            'message': f'Note updated for lead {data.get("lead_id")}'
        }

    def _create_task(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a task."""
        # Implement task creation
        return {
            'status': 'completed',
            'message': f'Task created: {data.get("title")}'
        }

    def _notify_user(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Send notification to user."""
        # Implement user notification
        return {
            'status': 'completed',
            'message': f'Notification sent to {data.get("user_id")}'
        }

    def _generate_report(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate and export report."""
        # Implement report generation
        return {
            'status': 'accepted',
            'report_id': 'placeholder',
            'message': 'Report generation started'
        }

    def _log_audit_event(self, event_type: str, severity: str, message: str, details: Dict[str, Any] = None):
        """Log audit event."""
        IntegrationAuditEvent.objects.create(
            connector=self.connector,
            event_type=event_type,
            severity=severity,
            message=message,
            details=details or {}
        )


class ZapierLikeWebhookHandler:
    """
    Handles webhook delivery with retries and DLQ.
    """

    def __init__(self, subscription):
        self.subscription = subscription
        self.max_retries = subscription.max_retries
        self.retry_backoff = subscription.retry_backoff_seconds

    def deliver_event(self, event_type: str, event_data: Dict[str, Any]) -> bool:
        """
        Deliver event to webhook endpoint with retry logic.

        Returns True if delivery successful, False otherwise.
        """
        payload = {
            'event_type': event_type,
            'data': event_data,
            'delivered_at': timezone.now().isoformat(),
            'subscription_id': str(self.subscription.id)
        }

        attempt_number = 1
        while attempt_number <= self.max_retries:
            try:
                success = self._attempt_delivery(payload, attempt_number)
                if success:
                    self._record_successful_delivery()
                    return True

                attempt_number += 1
                if attempt_number <= self.max_retries:
                    self._schedule_retry(attempt_number)

            except Exception as e:
                logger.error(f"Webhook delivery failed (attempt {attempt_number}): {e}")
                attempt_number += 1

        # All retries exhausted - send to DLQ
        self._send_to_dlq(payload)
        return False

    def _attempt_delivery(self, payload: Dict[str, Any], attempt_number: int) -> bool:
        """Attempt to deliver webhook."""
        headers = self._get_delivery_headers(payload)

        try:
            response = requests.post(
                self.subscription.webhook_url,
                json=payload,
                headers=headers,
                timeout=self.subscription.timeout_seconds
            )

            # Record attempt
            WebhookDeliveryAttempt.objects.create(
                subscription=self.subscription,
                event_type=payload['event_type'],
                event_id=payload['data'].get('aggregate_id'),
                payload=payload,
                attempt_number=attempt_number,
                status='success' if response.status_code < 300 else 'failed',
                http_status_code=response.status_code,
                response_body=response.text[:1000],  # Truncate for storage
                delivered_at=timezone.now()
            )

            return response.status_code < 300

        except requests.RequestException as e:
            # Record failed attempt
            WebhookDeliveryAttempt.objects.create(
                subscription=self.subscription,
                event_type=payload['event_type'],
                event_id=payload['data'].get('aggregate_id'),
                payload=payload,
                attempt_number=attempt_number,
                status='failed',
                error_message=str(e)
            )
            return False

    def _get_delivery_headers(self, payload: Dict[str, Any]) -> Dict[str, str]:
        """Get headers for webhook delivery including signature."""
        # In production, generate HMAC signature
        # secret = vault.get_secret(self.subscription.secret_reference)
        # signature = hmac.new(secret, json.dumps(payload).encode(), hashlib.sha256).hexdigest()

        return {
            'Content-Type': 'application/json',
            'User-Agent': 'UrbanHive-Integration/1.0',
            # 'X-Signature': signature,
            'X-Event-Type': payload['event_type']
        }

    def _schedule_retry(self, attempt_number: int):
        """Schedule next retry with exponential backoff."""
        delay = self.retry_backoff * (2 ** (attempt_number - 1))
        # In production, this would enqueue to Celery
        logger.info(f"Scheduling retry {attempt_number} in {delay} seconds")

    def _record_successful_delivery(self):
        """Update subscription with successful delivery."""
        self.subscription.last_successful_delivery = timezone.now()
        self.subscription.consecutive_failures = 0
        self.subscription.save(update_fields=['last_successful_delivery', 'consecutive_failures'])

    def _send_to_dlq(self, payload: Dict[str, Any]):
        """Send failed message to dead letter queue."""
        logger.error(f"Sending to DLQ: {self.subscription.webhook_url} - {payload['event_type']}")

        # Update subscription status
        self.subscription.status = 'failed'
        self.subscription.last_failure_at = timezone.now()
        self.subscription.consecutive_failures += 1
        self.subscription.last_error_message = f"Max retries ({self.max_retries}) exceeded"
        self.subscription.save()

        # In production, send to DLQ topic/queue
        # dlq_producer.send('webhook_dlq', {
        #     'subscription_id': str(self.subscription.id),
        #     'payload': payload,
        #     'failure_reason': 'max_retries_exceeded',
        #     'failed_at': timezone.now().isoformat()
        # })
