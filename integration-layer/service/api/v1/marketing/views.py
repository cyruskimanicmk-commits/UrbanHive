"""Marketing API views for Meta connector integration."""

import uuid
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db import transaction

from shared_rbac.permissions import has_permission
from finance.models.workflows import ApprovalWorkflow, WorkflowRule
from finance.constants import ApprovalStatus

from marketing.models import (
    MarketingJob, MarketingJobVersion, MarketingApproval,
    MarketingAssetRegistry, MetaTokenRegistry, MarketingAuditEvent,
    ConversionUploadBatch, InsightSnapshot
)
from marketing.services import MetaConnectorService, execute_marketing_job_task


class MarketingJobViewSet(viewsets.ModelViewSet):
    """ViewSet for managing marketing jobs."""

    queryset = MarketingJob.objects.all()
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filter queryset based on user permissions."""
        user = self.request.user

        # Filter by county/project scope if applicable
        queryset = MarketingJob.objects.all()

        # Add scope filtering based on shared_rbac
        # TODO: Implement scope filtering

        return queryset

    def perform_create(self, serializer):
        """Create marketing job with proper permissions and audit."""
        user = self.request.user

        # Check permissions
        if not has_permission(user, 'marketing.add_marketingjob'):
            return Response(
                {'error': 'Insufficient permissions'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Create job
        job = serializer.save(created_by=user)

        # Log audit event
        MarketingAuditEvent.objects.create(
            job=job,
            event_type='JOB_CREATED',
            user=user,
            event_data={'job_type': job.job_type}
        )

        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def submit_for_review(self, request, pk=None):
        """Submit job for review."""
        job = self.get_object()
        user = request.user

        if job.status != 'DRAFT':
            return Response(
                {'error': 'Only draft jobs can be submitted for review'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Create approval workflow
        workflow_rule = WorkflowRule.get_workflow_for_amount(
            'MARKETING_JOB',
            job.job_data.get('budget', 0)
        )

        if workflow_rule:
            workflow = ApprovalWorkflow.objects.create(
                workflow_type='MARKETING_JOB',
                entity_type='MarketingJob',
                entity_id=job.id,
                entity_description=job.human_summary,
                transaction_amount=job.job_data.get('budget', 0),
                requested_by=user,
                workflow_rule=workflow_rule
            )

            workflow.create_stages()
            job.approval_workflow = workflow
            job.status = 'REVIEW'
            job.save()

            # Log audit event
            MarketingAuditEvent.objects.create(
                job=job,
                event_type='JOB_SUBMITTED',
                user=user
            )

            return Response({'status': 'submitted_for_review'})

        return Response(
            {'error': 'No approval workflow configured'},
            status=status.HTTP_400_BAD_REQUEST
        )

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve job."""
        job = self.get_object()
        user = request.user

        if not job.approval_workflow:
            return Response(
                {'error': 'No approval workflow found'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Find pending approval stage
        stage = job.approval_workflow.stages.filter(
            status='PENDING'
        ).first()

        if not stage:
            return Response(
                {'error': 'No pending approval stage'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Approve stage
        stage.approve(user, request.data.get('comments', ''))

        if job.approval_workflow.status == ApprovalStatus.APPROVED:
            job.status = 'APPROVED'
            job.save()

            MarketingAuditEvent.objects.create(
                job=job,
                event_type='JOB_APPROVED',
                user=user
            )

        return Response({'status': 'approved'})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject job."""
        job = self.get_object()
        user = request.user

        if not job.approval_workflow:
            return Response(
                {'error': 'No approval workflow found'},
                status=status.HTTP_400_BAD_REQUEST
            )

        stage = job.approval_workflow.stages.filter(
            status='PENDING'
        ).first()

        if stage:
            stage.reject(user, request.data.get('comments', ''))

        job.status = 'REJECTED'
        job.save()

        MarketingAuditEvent.objects.create(
            job=job,
            event_type='JOB_REJECTED',
            user=user,
            event_data={'comments': request.data.get('comments')}
        )

        return Response({'status': 'rejected'})

    @action(detail=True, methods=['post'])
    def execute(self, request, pk=None):
        """Execute approved job."""
        job = self.get_object()
        user = request.user

        if job.status != 'APPROVED':
            return Response(
                {'error': 'Only approved jobs can be executed'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Execute job asynchronously
        task = execute_marketing_job_task.delay(str(job.id))

        return Response({
            'status': 'execution_started',
            'task_id': task.id
        })

    @action(detail=True, methods=['post'])
    def pause(self, request, pk=None):
        """Pause running job."""
        job = self.get_object()
        user = request.user

        if job.status not in ['EXECUTED', 'RUNNING']:
            return Response(
                {'error': 'Job is not in a pausable state'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Create pause job
        pause_job = MarketingJob.objects.create(
            job_type='CAMPAIGN_PAUSE' if 'CAMPAIGN' in job.job_type else 'AD_PAUSE',
            status='DRAFT',
            job_data={'target_job_id': str(job.id)},
            human_summary=f"Pause {job.job_type} job {job.job_id}",
            created_by=user,
            listing_id=job.listing_id,
            lead_id=job.lead_id,
            project_id=job.project_id,
            county_scope=job.county_scope
        )

        return Response({
            'status': 'pause_job_created',
            'pause_job_id': pause_job.job_id
        })

    @action(detail=True, methods=['post'])
    def resume(self, request, pk=None):
        """Resume paused job."""
        job = self.get_object()
        user = request.user

        if job.status != 'PAUSED':
            return Response(
                {'error': 'Job is not paused'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Create resume job
        resume_job = MarketingJob.objects.create(
            job_type='CAMPAIGN_RESUME' if 'CAMPAIGN' in job.job_type else 'AD_RESUME',
            status='DRAFT',
            job_data={'target_job_id': str(job.id)},
            human_summary=f"Resume {job.job_type} job {job.job_id}",
            created_by=user,
            listing_id=job.listing_id,
            lead_id=job.lead_id,
            project_id=job.project_id,
            county_scope=job.county_scope
        )

        return Response({
            'status': 'resume_job_created',
            'resume_job_id': resume_job.job_id
        })

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel job."""
        job = self.get_object()
        user = request.user

        if job.status in ['EXECUTED', 'FAILED', 'CANCELLED']:
            return Response(
                {'error': 'Job cannot be cancelled'},
                status=status.HTTP_400_BAD_REQUEST
            )

        job.status = 'CANCELLED'
        job.save()

        MarketingAuditEvent.objects.create(
            job=job,
            event_type='JOB_CANCELLED',
            user=user
        )

        return Response({'status': 'cancelled'})


class MarketingAssetViewSet(viewsets.ModelViewSet):
    """ViewSet for managing Meta assets."""

    queryset = MarketingAssetRegistry.objects.all()
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filter by active assets."""
        return MarketingAssetRegistry.objects.filter(is_active=True)

    @action(detail=False, methods=['post'])
    def connect_asset(self, request):
        """Connect a Meta asset."""
        user = request.user

        # Check admin permissions
        if not has_permission(user, 'marketing.connect_asset'):
            return Response(
                {'error': 'Admin permission required'},
                status=status.HTTP_403_FORBIDDEN
            )

        asset_data = request.data
        asset, created = MarketingAssetRegistry.objects.get_or_create(
            business_portfolio_id=asset_data['business_portfolio_id'],
            asset_type=asset_data['asset_type'],
            asset_id=asset_data['asset_id'],
            defaults={
                'asset_name': asset_data['asset_name'],
                'metadata': asset_data.get('metadata', {})
            }
        )

        if created:
            MarketingAuditEvent.objects.create(
                event_type='ASSET_CONNECTED',
                user=user,
                event_data=asset_data
            )

        return Response({
            'asset_id': asset.id,
            'created': created
        })

    @action(detail=False, methods=['get'])
    def list_connected(self, request):
        """List connected assets."""
        assets = self.get_queryset().values(
            'business_portfolio_id', 'asset_type', 'asset_name', 'asset_id'
        )

        return Response(list(assets))


class MetaTokenViewSet(viewsets.ModelViewSet):
    """ViewSet for managing Meta tokens."""

    queryset = MetaTokenRegistry.objects.all()
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filter by active tokens."""
        return MetaTokenRegistry.objects.filter(is_active=True)

    @action(detail=False, methods=['post'])
    def validate_token(self, request):
        """Validate token health."""
        user = request.user

        if not has_permission(user, 'marketing.validate_token'):
            return Response(
                {'error': 'Admin permission required'},
                status=status.HTTP_403_FORBIDDEN
            )

        vault_key_id = request.data['vault_key_id']
        token_registry = get_object_or_404(
            MetaTokenRegistry,
            vault_key_id=vault_key_id
        )

        # Validate token (mock implementation)
        is_valid = token_registry.expires_at > timezone.now()

        return Response({
            'vault_key_id': vault_key_id,
            'is_valid': is_valid,
            'expires_at': token_registry.expires_at
        })

    @action(detail=False, methods=['post'])
    def rotate_token(self, request):
        """Rotate token with dual control."""
        user = request.user

        if not has_permission(user, 'marketing.rotate_token'):
            return Response(
                {'error': 'Admin permission required'},
                status=status.HTTP_403_FORBIDDEN
            )

        # TODO: Implement dual control workflow
        # For now, mark as requiring approval

        vault_key_id = request.data['vault_key_id']
        new_token = request.data['new_token']

        # Mock rotation
        token_registry = get_object_or_404(
            MetaTokenRegistry,
            vault_key_id=vault_key_id
        )

        # Update token in vault (mock)
        vault_service = MetaConnectorService().vault_service
        vault_service.rotate_token(vault_key_id, {'token': new_token})

        # Update registry
        token_registry.expires_at = timezone.now() + timezone.timedelta(days=60)
        token_registry.save()

        MarketingAuditEvent.objects.create(
            event_type='TOKEN_ROTATED',
            user=user,
            event_data={'vault_key_id': vault_key_id}
        )

        return Response({'status': 'rotated'})

    @action(detail=False, methods=['post'])
    def revoke_token(self, request):
        """Revoke token."""
        user = request.user

        if not has_permission(user, 'marketing.revoke_token'):
            return Response(
                {'error': 'Admin permission required'},
                status=status.HTTP_403_FORBIDDEN
            )

        vault_key_id = request.data['vault_key_id']
        token_registry = get_object_or_404(
            MetaTokenRegistry,
            vault_key_id=vault_key_id
        )

        token_registry.is_active = False
        token_registry.save()

        MarketingAuditEvent.objects.create(
            event_type='TOKEN_REVOKED',
            user=user,
            event_data={'vault_key_id': vault_key_id}
        )

        return Response({'status': 'revoked'})


class MarketingInsightsViewSet(viewsets.ViewSet):
    """ViewSet for marketing insights."""

    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['get'])
    def pull_insights(self, request):
        """Pull campaign insights."""
        user = request.user

        campaign_ids = request.query_params.getlist('campaign_id')
        if not campaign_ids:
            return Response(
                {'error': 'Campaign IDs required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        connector = MetaConnectorService()
        token_data = connector._get_token_for_job(None)  # TODO: Fix this

        if not token_data:
            return Response(
                {'error': 'No valid token'},
                status=status.HTTP_400_BAD_REQUEST
            )

        insights = connector.pull_insights(campaign_ids, token_data)

        # Store insights snapshot
        for campaign_id, data in insights.items():
            InsightSnapshot.objects.create(
                job=None,  # TODO: Link to job
                insights_data=data,
                meta_campaign_id=campaign_id
            )

        return Response(insights)


class MarketingConversionsViewSet(viewsets.ViewSet):
    """ViewSet for conversion uploads."""

    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['post'])
    def upload_conversions(self, request):
        """Upload offline conversion events."""
        user = request.user

        events = request.data.get('events', [])
        dataset_id = request.data.get('dataset_id')

        if not events or not dataset_id:
            return Response(
                {'error': 'Events and dataset_id required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Create upload batch
        batch = ConversionUploadBatch.objects.create(
            batch_id=str(uuid.uuid4()),
            dataset_id=dataset_id,
            total_events=len(events)
        )

        # Queue async upload
        from marketing.services import upload_conversion_batch_task
        task = upload_conversion_batch_task.delay(str(batch.id))

        return Response({
            'batch_id': batch.batch_id,
            'task_id': task.id
        })

    @action(detail=False, methods=['get'])
    def upload_status(self, request):
        """Check upload status."""
        batch_id = request.query_params.get('batch_id')
        if not batch_id:
            return Response(
                {'error': 'batch_id required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        batch = get_object_or_404(ConversionUploadBatch, batch_id=batch_id)

        return Response({
            'batch_id': batch.batch_id,
            'status': batch.status,
            'total_events': batch.total_events,
            'uploaded_events': batch.uploaded_events,
            'failed_events': batch.failed_events,
            'upload_completed_at': batch.upload_completed_at
        })
