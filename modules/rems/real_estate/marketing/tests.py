# Marketing tests

"""Tests for Marketing module."""

import uuid
from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from unittest.mock import Mock, patch

from marketing.models import (
    MarketingJob, MarketingJobVersion, MarketingApproval,
    MarketingAssetRegistry, MetaTokenRegistry, ConnectorExecutionLog,
    ConnectorPayloadLog, MarketingAuditEvent, CampaignEntityMap,
    CreativeAsset, AudienceDefinition, BudgetSchedule, InsightSnapshot,
    ConversionUploadBatch, ConversionUploadResult
)
from marketing.services import MetaConnectorService, MetaConnectorError


class MarketingJobModelTest(TestCase):
    """Test MarketingJob model."""

    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def test_job_creation(self):
        """Test job creation with auto-generated job_id."""
        job = MarketingJob.objects.create(
            job_type='CAMPAIGN_CREATE',
            job_data={'campaign_name': 'Test Campaign'},
            human_summary='Test campaign creation',
            created_by=self.user
        )

        self.assertTrue(job.job_id.startswith('MJ-'))
        self.assertEqual(job.status, 'DRAFT')
        self.assertEqual(job.job_type, 'CAMPAIGN_CREATE')

    def test_job_status_transitions(self):
        """Test job status transitions."""
        job = MarketingJob.objects.create(
            job_type='CAMPAIGN_CREATE',
            job_data={'campaign_name': 'Test Campaign'},
            human_summary='Test campaign creation',
            created_by=self.user
        )

        # Test draft to review
        job.status = 'REVIEW'
        job.save()
        job.refresh_from_db()
        self.assertEqual(job.status, 'REVIEW')

        # Test review to approved
        job.status = 'APPROVED'
        job.save()
        job.refresh_from_db()
        self.assertEqual(job.status, 'APPROVED')


class MetaConnectorServiceTest(TestCase):
    """Test MetaConnectorService."""

    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

        # Create test token registry
        self.token_registry = MetaTokenRegistry.objects.create(
            vault_key_id='test_token_001',
            token_type='SYSTEM_USER',
            business_portfolio_id='123456789',
            expires_at=timezone.now() + timezone.timedelta(days=30),
            scopes=['ads_management', 'pages_read_engagement'],
            is_active=True
        )

        # Create test asset registry
        self.asset_registry = MarketingAssetRegistry.objects.create(
            business_portfolio_id='123456789',
            asset_type='AD_ACCOUNT',
            asset_id='123456789012345',
            asset_name='Test Ad Account',
            is_active=True
        )

        # Create test job
        self.job = MarketingJob.objects.create(
            job_type='CAMPAIGN_CREATE',
            job_data={
                'business_portfolio_id': '123456789',
                'campaign_name': 'Test Campaign',
                'objective': 'CONVERSIONS'
            },
            human_summary='Test campaign creation',
            created_by=self.user
        )

    @patch('marketing.services.requests.request')
    def test_execute_campaign_create_success(self, mock_request):
        """Test successful campaign creation."""
        # Mock successful API response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'id': '23851234567890123'}
        mock_request.return_value = mock_response

        # Mock vault service
        with patch.object(MetaConnectorService, '_get_default_vault_service') as mock_vault:
            mock_vault_instance = Mock()
            mock_vault_instance.get_token.return_value = 'test_access_token'
            mock_vault.return_value = mock_vault_instance

            connector = MetaConnectorService()
            result = connector.execute_job(self.job)

            # Verify result
            self.assertEqual(result['campaign_id'], '23851234567890123')

            # Verify job was updated
            self.job.refresh_from_db()
            self.assertEqual(self.job.status, 'EXECUTED')
            self.assertEqual(self.job.meta_campaign_id, '23851234567890123')

    @patch('marketing.services.requests.request')
    def test_execute_campaign_create_rate_limited(self, mock_request):
        """Test rate limiting handling."""
        # Mock rate limit response
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.json.return_value = {'error': {'message': 'Rate limit exceeded'}}
        mock_request.return_value = mock_response

        with patch.object(MetaConnectorService, '_get_default_vault_service') as mock_vault:
            mock_vault_instance = Mock()
            mock_vault_instance.get_token.return_value = 'test_access_token'
            mock_vault.return_value = mock_vault_instance

            connector = MetaConnectorService()

            with self.assertRaises(MetaConnectorError) as context:
                connector.execute_job(self.job)

            self.assertIn('Rate limit', str(context.exception))

    def test_rate_limiting(self):
        """Test rate limiting functionality."""
        connector = MetaConnectorService()

        # First call should succeed
        result1 = connector._check_rate_limits('123456789')
        self.assertIsNone(result1)

        # Mock cache to simulate rate limit hit
        with patch('marketing.services.cache.get') as mock_cache_get:
            mock_cache_get.return_value = 201  # Over limit

            with self.assertRaises(MetaConnectorError) as context:
                connector._check_rate_limits('123456789')

            self.assertIn('Rate limit exceeded', str(context.exception))

    def test_idempotency_hash_generation(self):
        """Test idempotency hash generation."""
        connector = MetaConnectorService()

        method = 'POST'
        endpoint = 'https://graph.facebook.com/v18.0/act_123/campaigns'
        payload = {'name': 'Test Campaign'}

        hash1 = connector._generate_action_hash(method, endpoint, payload)
        hash2 = connector._generate_action_hash(method, endpoint, payload)

        # Same input should produce same hash
        self.assertEqual(hash1, hash2)

        # Different input should produce different hash
        payload2 = {'name': 'Different Campaign'}
        hash3 = connector._generate_action_hash(method, endpoint, payload2)
        self.assertNotEqual(hash1, hash3)


class MarketingAssetRegistryTest(TestCase):
    """Test MarketingAssetRegistry model."""

    def test_asset_creation(self):
        """Test asset registry creation."""
        asset = MarketingAssetRegistry.objects.create(
            business_portfolio_id='123456789',
            asset_type='AD_ACCOUNT',
            asset_id='123456789012345',
            asset_name='Test Ad Account',
            is_active=True
        )

        self.assertEqual(asset.business_portfolio_id, '123456789')
        self.assertEqual(asset.asset_type, 'AD_ACCOUNT')
        self.assertEqual(asset.asset_name, 'Test Ad Account')
        self.assertTrue(asset.is_active)

    def test_asset_uniqueness(self):
        """Test asset uniqueness constraint."""
        MarketingAssetRegistry.objects.create(
            business_portfolio_id='123456789',
            asset_type='AD_ACCOUNT',
            asset_id='123456789012345',
            asset_name='Test Ad Account'
        )

        with self.assertRaises(Exception):  # Should raise IntegrityError
            MarketingAssetRegistry.objects.create(
                business_portfolio_id='123456789',
                asset_type='AD_ACCOUNT',
                asset_id='123456789012345',
                asset_name='Duplicate Ad Account'
            )


class MetaTokenRegistryTest(TestCase):
    """Test MetaTokenRegistry model."""

    def test_token_creation(self):
        """Test token registry creation."""
        token = MetaTokenRegistry.objects.create(
            vault_key_id='test_token_001',
            token_type='SYSTEM_USER',
            business_portfolio_id='123456789',
            expires_at=timezone.now() + timezone.timedelta(days=60),
            scopes=['ads_management'],
            is_active=True
        )

        self.assertEqual(token.vault_key_id, 'test_token_001')
        self.assertEqual(token.token_type, 'SYSTEM_USER')
        self.assertTrue(token.is_active)
        self.assertFalse(token.is_expired())

    def test_token_expiry_check(self):
        """Test token expiry checking."""
        # Expired token
        expired_token = MetaTokenRegistry.objects.create(
            vault_key_id='expired_token',
            token_type='SYSTEM_USER',
            business_portfolio_id='123456789',
            expires_at=timezone.now() - timezone.timedelta(days=1),
            scopes=['ads_management']
        )

        self.assertTrue(expired_token.is_expired())

        # Valid token
        valid_token = MetaTokenRegistry.objects.create(
            vault_key_id='valid_token',
            token_type='SYSTEM_USER',
            business_portfolio_id='123456789',
            expires_at=timezone.now() + timezone.timedelta(days=30),
            scopes=['ads_management']
        )

        self.assertFalse(valid_token.is_expired())


class ConversionUploadTest(TestCase):
    """Test conversion upload functionality."""

    def test_batch_creation(self):
        """Test conversion upload batch creation."""
        batch = ConversionUploadBatch.objects.create(
            batch_id='test_batch_001',
            dataset_id='123456789012345',
            total_events=100
        )

        self.assertEqual(batch.batch_id, 'test_batch_001')
        self.assertEqual(batch.status, 'PENDING')
        self.assertEqual(batch.total_events, 100)
        self.assertEqual(batch.uploaded_events, 0)

    def test_batch_status_update(self):
        """Test batch status updates."""
        batch = ConversionUploadBatch.objects.create(
            batch_id='test_batch_002',
            dataset_id='123456789012345',
            total_events=50
        )

        # Update to uploaded
        batch.status = 'UPLOADED'
        batch.uploaded_events = 48
        batch.failed_events = 2
        batch.upload_completed_at = timezone.now()
        batch.save()

        batch.refresh_from_db()
        self.assertEqual(batch.status, 'UPLOADED')
        self.assertEqual(batch.uploaded_events, 48)
        self.assertEqual(batch.failed_events, 2)
        self.assertIsNotNone(batch.upload_completed_at)


# Integration tests would go here
# These would test the full flow from job creation to execution
# with mocked Meta APIs

# Example integration test structure:
"""
class MarketingJobIntegrationTest(TestCase):
    def test_full_job_workflow(self):
        # Create job
        # Submit for approval
        # Approve job
        # Execute job
        # Verify results
        pass

    def test_conversion_upload_workflow(self):
        # Create conversion batch
        # Upload events
        # Verify batch status
        # Check results
        pass
"""
