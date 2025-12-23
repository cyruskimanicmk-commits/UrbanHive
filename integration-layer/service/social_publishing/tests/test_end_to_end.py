"""
End-to-end tests for Social Publishing Service.
Tests complete workflows including approvals, step-up verification, idempotency, and audit trails.
"""
import json
import uuid
from datetime import datetime, timedelta
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from unittest.mock import patch, MagicMock

from ..models.social_job import SocialJob, SocialJobReview, StepUpVerification
from ..models.approval import ApprovalRequest, ApprovalWorkflow
from ..models.audit import AuditEvent
from ..models.ai_ledger import AIActionLedger
from ..models.media import MediaAsset
from ..services.state_machine import SocialJobStateMachine
from ..services.risk_scoring import RiskScoringEngine
from ..services.stepup_auth import StepUpAuthenticationService
from ..services.content_safety import ContentSafetyService
from ..services.operational_safeguards import OperationalSafeguardsService
from ..permissions.rbac_roles import SocialPublishingRole, RBACManager

User = get_user_model()


class SocialPublishingEndToEndTest(TransactionTestCase):
    """
    End-to-end tests for complete social publishing workflows.
    """

    def setUp(self):
        """Set up test data and users."""
        # Create test users with different roles
        self.creator_user = User.objects.create_user(
            email='creator@test.com',
            first_name='Content',
            last_name='Creator'
        )

        self.reviewer_user = User.objects.create_user(
            email='reviewer@test.com',
            first_name='Brand',
            last_name='Reviewer'
        )

        self.compliance_user = User.objects.create_user(
            email='compliance@test.com',
            first_name='Compliance',
            last_name='Officer'
        )

        self.publisher_user = User.objects.create_user(
            email='publisher@test.com',
            first_name='Social',
            last_name='Publisher'
        )

        self.admin_user = User.objects.create_user(
            email='admin@test.com',
            first_name='System',
            last_name='Admin'
        )

        # Mock RBAC permissions (in real implementation, this would be set up properly)
        self._mock_permissions()

        # Create approval workflow
        self.workflow = ApprovalWorkflow.objects.create(
            name='Test Workflow',
            risk_threshold_low=20,
            risk_threshold_medium=50,
            risk_threshold_high=80,
            single_approver_roles=['Reviewer'],
            dual_approver_roles=['Reviewer', 'Compliance'],
            admin_approver_roles=['Admin1', 'Admin2']
        )

    def _mock_permissions(self):
        """Mock RBAC permissions for testing."""
        # In real implementation, this would use actual permission assignment
        pass

    def test_complete_job_lifecycle_with_approval(self):
        """
        Test complete job lifecycle: creation -> review -> approval -> publishing.
        Verifies approval workflow, state transitions, and audit trail.
        """
        # Step 1: Create job
        job_data = {
            'channel': 'x',
            'target_account': 'urbanhive',
            'post_type': 'text',
            'content': 'Exciting new property launch! Check out our latest development. #realestate',
            'hashtags': '#realestate #property #urbanhive',
            'business_anchor_type': 'project',
            'business_anchor_id': str(uuid.uuid4()),
            'idempotency_key': str(uuid.uuid4())
        }

        job = SocialJob.objects.create(
            **job_data,
            created_by=self.creator_user
        )

        # Verify job creation
        self.assertEqual(job.state, 'draft')
        self.assertIsNotNone(job.idempotency_key)

        # Check audit event created
        creation_events = AuditEvent.objects.filter(
            social_job=job,
            event_type='job_created'
        )
        self.assertEqual(creation_events.count(), 1)

        # Step 2: Submit for review
        state_machine = SocialJobStateMachine(job)
        success, message = state_machine.transition_to('brand_review', self.creator_user)
        self.assertTrue(success)
        job.refresh_from_db()
        self.assertEqual(job.state, 'brand_review')

        # Step 3: Brand review
        review = SocialJobReview.objects.create(
            social_job=job,
            review_type='brand_review',
            reviewer=self.reviewer_user,
            status='approved',
            comments='Brand approved'
        )

        # Step 4: Compliance review
        success, message = state_machine.transition_to('compliance_review', self.creator_user)
        self.assertTrue(success)

        compliance_review = SocialJobReview.objects.create(
            social_job=job,
            review_type='compliance_review',
            reviewer=self.compliance_user,
            status='approved',
            comments='Compliance approved'
        )

        # Step 5: Final approval
        success, message = state_machine.transition_to('approved', self.creator_user)
        self.assertTrue(success)
        job.refresh_from_db()
        self.assertEqual(job.state, 'approved')

        # Step 6: Create approval request
        approval = ApprovalRequest.objects.create(
            social_job=job,
            workflow=self.workflow,
            approval_type='final_approval',
            required_approvers=[str(self.publisher_user.id)],
            status='approved'
        )

        # Step 7: Step-up verification
        stepup_service = StepUpAuthenticationService()

        # Initiate step-up
        challenge_data = stepup_service.initiate_stepup(
            job, self.publisher_user, method='totp'
        )
        self.assertIn('verification_id', challenge_data)

        verification_id = challenge_data['verification_id']

        # Mock TOTP verification
        with patch.object(stepup_service, '_verify_totp') as mock_verify:
            mock_verify.return_value = (True, "TOTP verified")

            success, message = stepup_service.verify_stepup(
                verification_id,
                {'totp_code': '123456'},
                self.publisher_user
            )
            self.assertTrue(success)

        job.refresh_from_db()
        self.assertEqual(job.state, 'stepup_verified')

        # Step 8: Publish job
        with patch('social_publishing.connectors.x_connector.XConnector.post_content') as mock_post:
            mock_post.return_value = (str(uuid.uuid4()), None)

            success, message = state_machine.transition_to('published', self.publisher_user)
            self.assertTrue(success)

        job.refresh_from_db()
        self.assertEqual(job.state, 'published')
        self.assertIsNotNone(job.published_at)
        self.assertEqual(job.published_by, self.publisher_user)

        # Verify audit trail completeness
        audit_events = AuditEvent.objects.filter(social_job=job).order_by('occurred_at')
        event_types = [event.event_type for event in audit_events]

        expected_events = [
            'job_created',
            'state_change_brand_review',
            'state_change_compliance_review',
            'state_change_approved',
            'stepup_initiated',
            'stepup_verified',
            'state_change_published'
        ]

        for expected_event in expected_events:
            self.assertIn(expected_event, event_types,
                         f"Missing audit event: {expected_event}")

    def test_idempotency_prevention(self):
        """
        Test that duplicate jobs with same idempotency key are prevented.
        """
        idempotency_key = str(uuid.uuid4())

        job_data = {
            'channel': 'facebook',
            'target_account': 'urbanhive',
            'post_type': 'image',
            'content': 'Beautiful property for sale',
            'business_anchor_type': 'listing',
            'business_anchor_id': str(uuid.uuid4()),
            'idempotency_key': idempotency_key,
            'created_by': self.creator_user
        }

        # Create first job
        job1 = SocialJob.objects.create(**job_data)
        self.assertIsNotNone(job1.id)

        # Attempt to create duplicate
        with self.assertRaises(Exception):  # Should fail due to unique constraint
            job2 = SocialJob.objects.create(**job_data)

        # Verify only one job exists
        jobs = SocialJob.objects.filter(idempotency_key=idempotency_key)
        self.assertEqual(jobs.count(), 1)

    def test_risk_scoring_and_approval_routing(self):
        """
        Test that risk scoring correctly routes jobs to appropriate approval levels.
        """
        risk_engine = RiskScoringEngine()

        # Low risk job
        low_risk_job = SocialJob.objects.create(
            channel='linkedin',
            target_account='urbanhive',
            post_type='text',
            content='Professional update about industry trends.',
            business_anchor_type='project',
            business_anchor_id=str(uuid.uuid4()),
            created_by=self.creator_user
        )

        low_risk_score = risk_engine.calculate_risk_score(low_risk_job)
        approval_reqs = risk_engine.get_approval_requirements(low_risk_score)

        self.assertLess(low_risk_score, 30)  # Should be low risk
        self.assertEqual(approval_reqs['type'], 'single')

        # High risk job (advertisement with links)
        high_risk_job = SocialJob.objects.create(
            channel='facebook',
            target_account='urbanhive',
            post_type='ad',
            content='GUARANTEED returns on this investment! Act now and get rich quick!',
            links=[{'url': 'https://suspicious-link.com', 'display_text': 'Click here!'}],
            business_anchor_type='campaign',
            business_anchor_id=str(uuid.uuid4()),
            created_by=self.creator_user
        )

        high_risk_score = risk_engine.calculate_risk_score(high_risk_job)
        approval_reqs = risk_engine.get_approval_requirements(high_risk_score)

        self.assertGreater(high_risk_score, 70)  # Should be high risk
        self.assertIn(approval_reqs['type'], ['admin', 'admin_dual'])

    def test_content_safety_validation(self):
        """
        Test content safety checks prevent prohibited content.
        """
        safety_service = ContentSafetyService()

        # Safe content
        safe_job = SocialJob.objects.create(
            channel='instagram',
            target_account='urbanhive',
            post_type='image',
            content='Beautiful sunset view from our new property.',
            business_anchor_type='listing',
            business_anchor_id=str(uuid.uuid4()),
            created_by=self.creator_user
        )

        safe_results = safety_service.validate_content(safe_job)
        self.assertTrue(safe_results['is_safe'])

        # Prohibited content
        prohibited_job = SocialJob.objects.create(
            channel='x',
            target_account='urbanhive',
            post_type='text',
            content='Buy our pills for guaranteed weight loss! No risk guaranteed!',
            links=[{'url': 'https://spam-site.com', 'display_text': 'Order now'}],
            business_anchor_type='listing',
            business_anchor_id=str(uuid.uuid4()),
            created_by=self.creator_user
        )

        prohibited_results = safety_service.validate_content(prohibited_job)
        self.assertFalse(prohibited_results['is_safe'])
        self.assertGreater(len(prohibited_results['issues']), 0)

        # Check for specific issues
        issue_types = [issue['type'] for issue in prohibited_results['issues']]
        self.assertIn('prohibited_claim', issue_types)

    def test_stepup_enforcement(self):
        """
        Test that step-up verification is required and enforced for publishing.
        """
        job = SocialJob.objects.create(
            channel='tiktok',
            target_account='urbanhive',
            post_type='video',
            content='Fun property tour video!',
            business_anchor_type='listing',
            business_anchor_id=str(uuid.uuid4()),
            created_by=self.creator_user
        )

        safeguards = OperationalSafeguardsService()

        # Job should not be publishable without approvals and step-up
        validation = safeguards.validate_job_before_publish(job, self.publisher_user)
        self.assertFalse(validation['can_publish'])
        self.assertIn('requires_stepup', [block.lower() for block in validation['blockers']])

        # Set up job for publishing (mock approvals)
        job.state = 'approved'
        job.save()

        # Still not publishable without step-up
        validation = safeguards.validate_job_before_publish(job, self.publisher_user)
        self.assertFalse(validation['can_publish'])

        # Add valid step-up verification
        verification = StepUpVerification.objects.create(
            social_job=job,
            method='webauthn',
            user=self.publisher_user,
            challenge='test_challenge',
            expires_at=timezone.now() + timedelta(hours=1),
            is_valid=True,
            verified_at=timezone.now()
        )

        # Now should be publishable
        validation = safeguards.validate_job_before_publish(job, self.publisher_user)
        self.assertTrue(validation['can_publish'])

    def test_audit_trail_immutability(self):
        """
        Test that audit trail is immutable and complete.
        """
        job = SocialJob.objects.create(
            channel='x',
            target_account='urbanhive',
            post_type='text',
            content='Test job for audit trail',
            business_anchor_type='project',
            business_anchor_id=str(uuid.uuid4()),
            created_by=self.creator_user
        )

        initial_audit_count = AuditEvent.objects.filter(social_job=job).count()

        # Perform several operations
        state_machine = SocialJobStateMachine(job)
        state_machine.transition_to('brand_review', self.creator_user)

        SocialJobReview.objects.create(
            social_job=job,
            review_type='brand_review',
            reviewer=self.reviewer_user,
            status='approved'
        )

        state_machine.transition_to('approved', self.creator_user)

        # Check audit events were created
        final_audit_count = AuditEvent.objects.filter(social_job=job).count()
        self.assertGreater(final_audit_count, initial_audit_count)

        # Verify all events have required fields
        audit_events = AuditEvent.objects.filter(social_job=job)
        for event in audit_events:
            self.assertIsNotNone(event.event_type)
            self.assertIsNotNone(event.actor)
            self.assertIsNotNone(event.occurred_at)
            self.assertIsNotNone(event.signature)  # Immutability signature
            self.assertEqual(event.category, 'creation')  # Should be set correctly

        # Verify events are in chronological order
        events_by_time = list(audit_events.order_by('occurred_at'))
        for i in range(1, len(events_by_time)):
            self.assertLessEqual(events_by_time[i-1].occurred_at,
                               events_by_time[i].occurred_at)

    def test_ai_assistance_workflow(self):
        """
        Test AI assistance workflow with ledger tracking.
        """
        job = SocialJob.objects.create(
            channel='facebook',
            target_account='urbanhive',
            post_type='text',
            content='Basic property description',
            business_anchor_type='listing',
            business_anchor_id=str(uuid.uuid4()),
            created_by=self.creator_user
        )

        # Mock AI assistance request
        with patch('social_publishing.services.ai_assistance.AIAssistanceService._execute_ai_request') as mock_ai:
            mock_ai.return_value = {
                'response': {'improved_content': 'Enhanced property description with better copy'},
                'model_used': 'gpt-4',
                'tokens_used': 150,
                'processing_time_ms': 2000
            }

            from ..services.ai_assistance import AIAssistanceService
            ai_service = AIAssistanceService()

            result = ai_service.request_ai_assistance(
                job, 'suggest_edit', self.creator_user,
                prompt_data={'focus': 'clarity'}
            )

            self.assertTrue(result['success'])
            self.assertIn('response', result)

            # Check AI ledger entry was created
            ledger_entries = AIActionLedger.objects.filter(social_job=job)
            self.assertEqual(ledger_entries.count(), 1)

            entry = ledger_entries.first()
            self.assertEqual(entry.tier, 'tier_1')  # Based on user permissions
            self.assertEqual(entry.action_type, 'suggest_edit')
            self.assertIsNotNone(entry.signature)  # Should be signed

    def test_emergency_stop_functionality(self):
        """
        Test emergency stop prevents all publishing operations.
        """
        safeguards = OperationalSafeguardsService()

        # Initially no emergency stop
        is_active, reason = safeguards.check_emergency_stop()
        self.assertFalse(is_active)

        # Activate emergency stop
        success = safeguards.activate_emergency_stop(
            "Security incident detected",
            duration=3600,
            activated_by=str(self.admin_user.id)
        )
        self.assertTrue(success)

        # Check emergency stop is active
        is_active, reason = safeguards.check_emergency_stop()
        self.assertTrue(is_active)
        self.assertEqual(reason, "Security incident detected")

        # Verify publishing is blocked
        job = SocialJob.objects.create(
            channel='instagram',
            target_account='urbanhive',
            post_type='image',
            content='Test post',
            business_anchor_type='listing',
            business_anchor_id=str(uuid.uuid4()),
            created_by=self.creator_user,
            state='stepup_verified'
        )

        validation = safeguards.validate_job_before_publish(job, self.publisher_user)
        self.assertFalse(validation['can_publish'])
        self.assertIn('emergency stop', ' '.join(validation['blockers']).lower())

        # Deactivate emergency stop
        success = safeguards.deactivate_emergency_stop(str(self.admin_user.id))
        self.assertTrue(success)

        # Check emergency stop is deactivated
        is_active, reason = safeguards.check_emergency_stop()
        self.assertFalse(is_active)

    def test_media_processing_workflow(self):
        """
        Test media upload, processing, and access workflow.
        """
        from ..services.media_handler import MediaHandlerService
        media_service = MediaHandlerService()

        # Mock file content
        test_content = b'fake image content for testing'
        filename = 'test_image.jpg'

        # Process upload
        with patch.object(media_service, '_scan_for_malware') as mock_scan:
            mock_scan.return_value = {'status': 'clean'}

            with patch.object(media_service, '_encrypt_and_store') as mock_encrypt:
                mock_encrypt.return_value = ('encrypted/path.jpg', b'fake_iv')

                result = media_service.process_upload(
                    test_content, filename, self.creator_user
                )

                self.assertTrue(result['success'])
                self.assertIn('asset_id', result)

        # Verify media asset was created
        asset_id = result['asset_id']
        asset = MediaAsset.objects.get(id=asset_id)

        self.assertEqual(asset.original_filename, filename)
        self.assertEqual(asset.uploaded_by, self.creator_user)
        self.assertEqual(asset.malware_scan_status, 'clean')

        # Test signed URL generation
        signed_url = media_service.generate_signed_url(asset)
        self.assertIn('expiry', signed_url)
        self.assertIn('signature', signed_url)

    def test_rate_limiting_enforcement(self):
        """
        Test that rate limiting prevents abuse.
        """
        safeguards = OperationalSafeguardsService()

        # Test successful requests within limits
        for i in range(5):
            allowed, info = safeguards.check_platform_rate_limit('x', 'test_account')
            self.assertTrue(allowed)
            self.assertEqual(info['current_count'], i + 1)

        # Mock rate limit exceeded (would need to manipulate cache in real test)
        # This demonstrates the structure for testing rate limits

    def test_workflow_integrity(self):
        """
        Test that the complete workflow maintains data integrity.
        """
        # Create a job and take it through the full workflow
        job = SocialJob.objects.create(
            channel='linkedin',
            target_account='urbanhive',
            post_type='text',
            content='Professional property announcement for our network.',
            business_anchor_type='project',
            business_anchor_id=str(uuid.uuid4()),
            created_by=self.creator_user
        )

        initial_state = job.state
        initial_audit_count = AuditEvent.objects.filter(social_job=job).count()

        # Go through state transitions
        state_machine = SocialJobStateMachine(job)

        # Each transition should be valid and create audit events
        transitions = [
            ('brand_review', self.creator_user),
            ('compliance_review', self.creator_user),
            ('approved', self.creator_user),
        ]

        for new_state, user in transitions:
            success, message = state_machine.transition_to(new_state, user)
            self.assertTrue(success, f"Failed to transition to {new_state}: {message}")

            job.refresh_from_db()
            self.assertEqual(job.state, new_state)

            # Check audit event was created
            audit_count = AuditEvent.objects.filter(social_job=job).count()
            self.assertGreater(audit_count, initial_audit_count)
            initial_audit_count = audit_count

        # Verify final state
        job.refresh_from_db()
        self.assertEqual(job.state, 'approved')

        # Verify all required relationships exist
        self.assertIsNotNone(job.created_by)
        self.assertIsNotNone(job.business_anchor_id)

        # Verify audit trail continuity
        audit_events = AuditEvent.objects.filter(social_job=job).order_by('occurred_at')
        states_in_audit = []

        for event in audit_events:
            if 'state_change' in event.event_type:
                old_state = event.old_values.get('state')
                new_state = event.new_values.get('state')
                if old_state:
                    states_in_audit.append((old_state, new_state))

        # Verify state progression in audit trail
        expected_progression = [
            ('draft', 'brand_review'),
            ('brand_review', 'compliance_review'),
            ('compliance_review', 'approved')
        ]

        self.assertEqual(states_in_audit, expected_progression)
