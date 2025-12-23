"""Serializers for Marketing API."""

from rest_framework import serializers
from marketing.models import (
    MarketingJob, MarketingJobVersion, MarketingApproval,
    MarketingAssetRegistry, MetaTokenRegistry, MarketingAuditEvent,
    ConversionUploadBatch, InsightSnapshot
)


class MarketingJobSerializer(serializers.ModelSerializer):
    """Serializer for MarketingJob."""

    class Meta:
        model = MarketingJob
        fields = [
            'id', 'job_id', 'job_type', 'status', 'job_data',
            'human_summary', 'created_at', 'updated_at', 'created_by',
            'executed_at', 'executed_by', 'meta_campaign_id',
            'meta_ad_set_id', 'meta_ad_id', 'meta_creative_id',
            'correlation_id', 'request_id', 'listing_id', 'lead_id',
            'project_id', 'county_scope'
        ]
        read_only_fields = ['id', 'job_id', 'created_at', 'updated_at', 'created_by']


class MarketingJobVersionSerializer(serializers.ModelSerializer):
    """Serializer for MarketingJobVersion."""

    class Meta:
        model = MarketingJobVersion
        fields = ['id', 'job', 'version_number', 'changes', 'change_reason', 'created_at']
        read_only_fields = ['id', 'created_at']


class MarketingApprovalSerializer(serializers.ModelSerializer):
    """Serializer for MarketingApproval."""

    class Meta:
        model = MarketingApproval
        fields = ['id', 'job', 'approval_type', 'approved_by', 'approved_at', 'comments']
        read_only_fields = ['id', 'approved_at']


class MarketingAssetRegistrySerializer(serializers.ModelSerializer):
    """Serializer for MarketingAssetRegistry."""

    class Meta:
        model = MarketingAssetRegistry
        fields = [
            'id', 'business_portfolio_id', 'asset_type', 'asset_id',
            'asset_name', 'is_active', 'metadata', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class MetaTokenRegistrySerializer(serializers.ModelSerializer):
    """Serializer for MetaTokenRegistry."""

    class Meta:
        model = MetaTokenRegistry
        fields = [
            'id', 'vault_key_id', 'token_type', 'business_portfolio_id',
            'expires_at', 'scopes', 'is_active', 'metadata', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'vault_key_id']


class MarketingAuditEventSerializer(serializers.ModelSerializer):
    """Serializer for MarketingAuditEvent."""

    class Meta:
        model = MarketingAuditEvent
        fields = [
            'id', 'job', 'event_type', 'user', 'event_data',
            'ip_address', 'user_agent', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class ConversionUploadBatchSerializer(serializers.ModelSerializer):
    """Serializer for ConversionUploadBatch."""

    class Meta:
        model = ConversionUploadBatch
        fields = [
            'id', 'batch_id', 'dataset_id', 'status', 'total_events',
            'uploaded_events', 'failed_events', 'upload_started_at',
            'upload_completed_at', 'error_details', 'created_at'
        ]
        read_only_fields = [
            'id', 'batch_id', 'uploaded_events', 'failed_events',
            'upload_started_at', 'upload_completed_at', 'created_at'
        ]


class InsightSnapshotSerializer(serializers.ModelSerializer):
    """Serializer for InsightSnapshot."""

    class Meta:
        model = InsightSnapshot
        fields = [
            'id', 'job', 'snapshot_date', 'insights_data',
            'meta_campaign_id', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


# Request/Response serializers for specific actions
class JobSubmissionSerializer(serializers.Serializer):
    """Serializer for job submission."""
    comments = serializers.CharField(required=False, allow_blank=True)


class JobApprovalSerializer(serializers.Serializer):
    """Serializer for job approval."""
    comments = serializers.CharField(required=False, allow_blank=True)


class JobRejectionSerializer(serializers.Serializer):
    """Serializer for job rejection."""
    comments = serializers.CharField(required=True)


class AssetConnectionSerializer(serializers.Serializer):
    """Serializer for connecting Meta assets."""
    business_portfolio_id = serializers.CharField(max_length=100)
    asset_type = serializers.ChoiceField(choices=MarketingAssetRegistry.ASSET_TYPES)
    asset_id = serializers.CharField(max_length=100)
    asset_name = serializers.CharField(max_length=255)
    metadata = serializers.DictField(required=False)


class TokenValidationSerializer(serializers.Serializer):
    """Serializer for token validation."""
    vault_key_id = serializers.CharField(max_length=255)


class TokenRotationSerializer(serializers.Serializer):
    """Serializer for token rotation."""
    vault_key_id = serializers.CharField(max_length=255)
    new_token = serializers.CharField(max_length=1000)
    approval_code = serializers.CharField(max_length=100, required=False)


class TokenRevocationSerializer(serializers.Serializer):
    """Serializer for token revocation."""
    vault_key_id = serializers.CharField(max_length=255)


class InsightsPullSerializer(serializers.Serializer):
    """Serializer for insights pull."""
    campaign_ids = serializers.ListField(
        child=serializers.CharField(max_length=100),
        required=False
    )
    ad_set_ids = serializers.ListField(
        child=serializers.CharField(max_length=100),
        required=False
    )
    ad_ids = serializers.ListField(
        child=serializers.CharField(max_length=100),
        required=False
    )
    date_preset = serializers.ChoiceField(
        choices=[
            ('today', 'Today'),
            ('yesterday', 'Yesterday'),
            ('last_7d', 'Last 7 Days'),
            ('last_14d', 'Last 14 Days'),
            ('last_28d', 'Last 28 Days'),
            ('last_30d', 'Last 30 Days'),
            ('last_90d', 'Last 90 Days'),
        ],
        required=False,
        default='last_30d'
    )


class ConversionUploadSerializer(serializers.Serializer):
    """Serializer for conversion uploads."""
    dataset_id = serializers.CharField(max_length=100)
    events = serializers.ListField(
        child=serializers.DictField(),
        min_length=1
    )


class UploadStatusSerializer(serializers.Serializer):
    """Serializer for upload status check."""
    batch_id = serializers.CharField(max_length=100)
