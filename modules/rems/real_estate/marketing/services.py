"""Meta connector services for Facebook/Instagram marketing API integration."""

import uuid
import time
import hashlib
import json
from typing import Dict, List, Optional, Any, Tuple
from django.conf import settings
from django.utils import timezone
from django.core.cache import cache
from django.db import transaction
from celery import shared_task
from requests.exceptions import RequestException

from .models import (
    MarketingJob, MetaTokenRegistry, MarketingAssetRegistry,
    ConnectorExecutionLog, ConnectorPayloadLog, MarketingAuditEvent,
    ConversionUploadBatch, ConversionUploadResult
)


class MetaConnectorError(Exception):
    """Base exception for Meta connector errors."""
    pass


class MetaRateLimitError(MetaConnectorError):
    """Rate limit exceeded error."""
    pass


class MetaAuthError(MetaConnectorError):
    """Authentication error."""
    pass


class MetaConnectorService:
    """Service for interacting with Meta Marketing APIs."""

    # Meta API endpoints
    BASE_URL = "https://graph.facebook.com/v18.0"
    MARKETING_API_URL = f"{BASE_URL}/act_"
    INSIGHTS_URL = f"{BASE_URL}/insights"

    # Rate limiting
    RATE_LIMIT_REQUESTS = 200  # requests per hour
    RATE_LIMIT_WINDOW = 3600   # 1 hour in seconds

    # Retry configuration
    MAX_RETRIES = 3
    RETRY_BACKOFF = 2  # exponential backoff multiplier
    RETRY_JITTER = 0.1  # jitter factor

    def __init__(self, vault_service=None):
        """Initialize the Meta connector service.

        Args:
            vault_service: Service for accessing token vault (optional)
        """
        self.vault_service = vault_service or self._get_default_vault_service()

    def _get_default_vault_service(self):
        """Get default vault service implementation."""
        # TODO: Implement vault service integration
        # For now, return a mock implementation
        class MockVaultService:
            def get_token(self, vault_key_id):
                # Mock implementation - replace with actual vault integration
                return "mock_access_token"

            def store_token(self, vault_key_id, token_data):
                # Mock implementation
                pass

            def rotate_token(self, vault_key_id, new_token_data):
                # Mock implementation
                pass

        return MockVaultService()

    def execute_job(self, job: MarketingJob) -> Dict[str, Any]:
        """Execute a marketing job against Meta APIs.

        Args:
            job: MarketingJob instance to execute

        Returns:
            Dict containing execution results
        """
        execution_log = None

        try:
            # Create execution log
            execution_log = ConnectorExecutionLog.objects.create(
                job=job,
                status='STARTED'
            )

            # Validate job status
            if job.status != 'APPROVED':
                raise MetaConnectorError(f"Job {job.job_id} is not approved for execution")

            # Get token for business portfolio
            token_data = self._get_token_for_job(job)
            if not token_data:
                raise MetaAuthError(f"No valid token found for job {job.job_id}")

            # Check rate limits
            self._check_rate_limits(token_data['business_portfolio_id'])

            # Execute based on job type
            result = self._execute_job_type(job, token_data)

            # Update execution log
            execution_log.status = 'SUCCESS'
            execution_log.completed_at = timezone.now()
            execution_log.save()

            # Update job status
            job.status = 'EXECUTED'
            job.executed_at = timezone.now()
            job.save()

            return result

        except Exception as e:
            # Handle execution failure
            if execution_log:
                execution_log.status = 'FAILED'
                execution_log.completed_at = timezone.now()
                execution_log.error_message = str(e)
                execution_log.save()

            job.status = 'FAILED'
            job.save()

            # Log audit event
            MarketingAuditEvent.objects.create(
                job=job,
                event_type='JOB_FAILED',
                user=job.created_by,
                event_data={'error': str(e)}
            )

            raise

    def _get_token_for_job(self, job: MarketingJob) -> Optional[Dict[str, Any]]:
        """Get valid token for job execution.

        Args:
            job: MarketingJob instance

        Returns:
            Token data dict or None
        """
        # Find active token for business portfolio
        # This is a simplified implementation
        token_registry = MetaTokenRegistry.objects.filter(
            is_active=True,
            expires_at__gt=timezone.now()
        ).first()

        if not token_registry:
            return None

        # Get token from vault
        token = self.vault_service.get_token(token_registry.vault_key_id)
        if not token:
            return None

        return {
            'token': token,
            'business_portfolio_id': token_registry.business_portfolio_id,
            'scopes': token_registry.scopes
        }

    def _check_rate_limits(self, business_portfolio_id: str):
        """Check and enforce rate limits.

        Args:
            business_portfolio_id: Business portfolio ID

        Raises:
            MetaRateLimitError: If rate limit exceeded
        """
        cache_key = f"meta_rate_limit_{business_portfolio_id}"
        current_count = cache.get(cache_key, 0)

        if current_count >= self.RATE_LIMIT_REQUESTS:
            raise MetaRateLimitError("Rate limit exceeded")

        # Increment counter
        cache.set(cache_key, current_count + 1, self.RATE_LIMIT_WINDOW)

    def _execute_job_type(self, job: MarketingJob, token_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute job based on its type.

        Args:
            job: MarketingJob instance
            token_data: Token data dict

        Returns:
            Execution result dict
        """
        job_type = job.job_type

        if job_type.startswith('CAMPAIGN_'):
            return self._execute_campaign_operation(job, token_data)
        elif job_type.startswith('AD_SET_'):
            return self._execute_ad_set_operation(job, token_data)
        elif job_type.startswith('AD_'):
            return self._execute_ad_operation(job, token_data)
        elif job_type.startswith('CREATIVE_'):
            return self._execute_creative_operation(job, token_data)
        elif job_type.startswith('INSTAGRAM_'):
            return self._execute_instagram_operation(job, token_data)
        elif job_type == 'INSIGHTS_PULL':
            return self._execute_insights_operation(job, token_data)
        else:
            raise MetaConnectorError(f"Unsupported job type: {job_type}")

    def _execute_campaign_operation(self, job: MarketingJob, token_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute campaign-related operations.

        Args:
            job: MarketingJob instance
            token_data: Token data dict

        Returns:
            Execution result dict
        """
        operation = job.job_type.split('_')[1]  # CREATE, UPDATE, PAUSE, etc.
        ad_account_id = self._get_ad_account_id(job)

        endpoint = f"{self.MARKETING_API_URL}{ad_account_id}/campaigns"

        if operation == 'CREATE':
            payload = job.job_data
            response = self._make_api_call('POST', endpoint, payload, token_data)
            campaign_id = response.get('id')

            # Update job with Meta IDs
            job.meta_campaign_id = campaign_id
            job.save()

            return {'campaign_id': campaign_id}

        elif operation == 'UPDATE':
            campaign_id = job.meta_campaign_id
            if not campaign_id:
                raise MetaConnectorError("Campaign ID not found for update operation")

            endpoint = f"{self.BASE_URL}/{campaign_id}"
            payload = job.job_data
            response = self._make_api_call('POST', endpoint, payload, token_data)

            return {'campaign_id': campaign_id}

        elif operation == 'PAUSE':
            campaign_id = job.meta_campaign_id
            if not campaign_id:
                raise MetaConnectorError("Campaign ID not found for pause operation")

            endpoint = f"{self.BASE_URL}/{campaign_id}"
            payload = {'status': 'PAUSED'}
            response = self._make_api_call('POST', endpoint, payload, token_data)

            return {'campaign_id': campaign_id}

        # Add similar logic for RESUME, DELETE operations
        # ...

        raise MetaConnectorError(f"Unsupported campaign operation: {operation}")

    def _execute_ad_set_operation(self, job: MarketingJob, token_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute ad set operations."""
        # Similar implementation to campaign operations
        pass

    def _execute_ad_operation(self, job: MarketingJob, token_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute ad operations."""
        # Similar implementation to campaign operations
        pass

    def _execute_creative_operation(self, job: MarketingJob, token_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute creative operations."""
        # Implementation for creative management
        pass

    def _execute_instagram_operation(self, job: MarketingJob, token_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Instagram operations."""
        # Implementation for Instagram posting
        pass

    def _execute_insights_operation(self, job: MarketingJob, token_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute insights pulling operations."""
        # Implementation for insights retrieval
        pass

    def _get_ad_account_id(self, job: MarketingJob) -> str:
        """Get ad account ID for job.

        Args:
            job: MarketingJob instance

        Returns:
            Ad account ID string
        """
        # Find ad account from asset registry
        asset = MarketingAssetRegistry.objects.filter(
            business_portfolio_id=job.job_data.get('business_portfolio_id'),
            asset_type='AD_ACCOUNT',
            is_active=True
        ).first()

        if not asset:
            raise MetaConnectorError("No ad account found for job")

        return asset.asset_id

    def _make_api_call(self, method: str, endpoint: str, payload: Dict[str, Any],
                      token_data: Dict[str, Any], retry_count: int = 0) -> Dict[str, Any]:
        """Make API call to Meta with retry logic.

        Args:
            method: HTTP method
            endpoint: API endpoint
            payload: Request payload
            token_data: Token data dict
            retry_count: Current retry count

        Returns:
            API response dict

        Raises:
            MetaConnectorError: On API errors
        """
        import requests

        # Generate idempotency key for this call
        action_hash = self._generate_action_hash(method, endpoint, payload)
        idempotency_key = f"{action_hash}_{uuid.uuid4()}"

        # Log the payload
        execution_log = ConnectorExecutionLog.objects.filter(
            job__id=payload.get('job_id')
        ).last()

        if execution_log:
            ConnectorPayloadLog.objects.create(
                job_id=payload.get('job_id'),
                execution_log=execution_log,
                api_endpoint=endpoint,
                http_method=method,
                request_payload=payload,
                idempotency_key=idempotency_key
            )

        # Prepare request
        headers = {
            'Authorization': f'Bearer {token_data["token"]}',
            'Content-Type': 'application/json',
        }

        params = {}
        if method.upper() == 'GET':
            params = payload
            data = None
        else:
            data = json.dumps(payload)
            params = None

        try:
            response = requests.request(
                method=method,
                url=endpoint,
                headers=headers,
                params=params,
                data=data,
                timeout=30
            )

            # Update payload log with response
            payload_log = ConnectorPayloadLog.objects.filter(
                idempotency_key=idempotency_key
            ).last()
            if payload_log:
                payload_log.response_payload = response.json() if response.content else {}
                payload_log.response_status = response.status_code
                payload_log.save()

            if response.status_code == 200:
                return response.json()
            elif response.status_code == 429:  # Rate limited
                if retry_count < self.MAX_RETRIES:
                    delay = self._calculate_retry_delay(retry_count)
                    time.sleep(delay)
                    return self._make_api_call(method, endpoint, payload, token_data, retry_count + 1)
                else:
                    raise MetaRateLimitError("Rate limit exceeded after retries")
            elif response.status_code in [401, 403]:
                raise MetaAuthError(f"Authentication failed: {response.text}")
            else:
                raise MetaConnectorError(f"API error {response.status_code}: {response.text}")

        except RequestException as e:
            if retry_count < self.MAX_RETRIES:
                delay = self._calculate_retry_delay(retry_count)
                time.sleep(delay)
                return self._make_api_call(method, endpoint, payload, token_data, retry_count + 1)
            else:
                raise MetaConnectorError(f"Request failed after retries: {str(e)}")

    def _generate_action_hash(self, method: str, endpoint: str, payload: Dict[str, Any]) -> str:
        """Generate hash for idempotency.

        Args:
            method: HTTP method
            endpoint: API endpoint
            payload: Request payload

        Returns:
            SHA256 hash string
        """
        content = f"{method}{endpoint}{json.dumps(payload, sort_keys=True)}"
        return hashlib.sha256(content.encode()).hexdigest()

    def _calculate_retry_delay(self, retry_count: int) -> float:
        """Calculate retry delay with exponential backoff and jitter.

        Args:
            retry_count: Current retry count

        Returns:
            Delay in seconds
        """
        import random
        base_delay = self.RETRY_BACKOFF ** retry_count
        jitter = random.uniform(-self.RETRY_JITTER, self.RETRY_JITTER) * base_delay
        return base_delay + jitter

    def upload_conversion_events(self, batch: ConversionUploadBatch) -> Dict[str, Any]:
        """Upload conversion events to Meta.

        Args:
            batch: ConversionUploadBatch instance

        Returns:
            Upload result dict
        """
        # Implementation for Conversions API
        # This would upload events to Meta datasets
        pass

    def pull_insights(self, campaign_ids: List[str], token_data: Dict[str, Any]) -> Dict[str, Any]:
        """Pull insights for campaigns.

        Args:
            campaign_ids: List of campaign IDs
            token_data: Token data dict

        Returns:
            Insights data dict
        """
        # Implementation for pulling campaign insights
        pass


# Celery tasks for async execution
@shared_task(bind=True, max_retries=3)
def execute_marketing_job_task(self, job_id: str):
    """Celery task to execute marketing job asynchronously.

    Args:
        job_id: MarketingJob ID
    """
    try:
        job = MarketingJob.objects.get(id=job_id)
        connector = MetaConnectorService()
        result = connector.execute_job(job)

        return result

    except MarketingJob.DoesNotExist:
        raise self.retry(countdown=60)
    except Exception as e:
        # Handle retry logic
        if self.request.retries < self.max_retries:
            delay = 2 ** self.request.retries
            raise self.retry(countdown=delay, exc=e)
        else:
            # Send to dead letter queue
            # TODO: Implement DLQ handling
            raise e


@shared_task
def upload_conversion_batch_task(batch_id: str):
    """Celery task to upload conversion batch.

    Args:
        batch_id: ConversionUploadBatch ID
    """
    try:
        batch = ConversionUploadBatch.objects.get(id=batch_id)
        connector = MetaConnectorService()
        result = connector.upload_conversion_events(batch)

        return result

    except Exception as e:
        # Handle errors
        batch.status = 'FAILED'
        batch.error_details = {'error': str(e)}
        batch.save()
        raise e
