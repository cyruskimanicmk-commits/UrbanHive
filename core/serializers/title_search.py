"""
Serializers for Title Search Request workflow.
"""
from rest_framework import serializers
from core.models.title_search import TitleSearchRequest, TitleSearchCase, TitleSearchAuditEvent
from core.models.party import Party


class TitleSearchRequestSerializer(serializers.ModelSerializer):
    """Serializer for Title Search Request."""
    
    requestor_name = serializers.CharField(required=True)
    requestor_email = serializers.EmailField(required=True)
    requestor_phone = serializers.CharField(required=True)
    
    class Meta:
        model = TitleSearchRequest
        fields = [
            "id",
            "case_number",
            "title_number",
            "registry_section",
            "parcel",
            "plot",
            "requestor",
            "requestor_name",
            "requestor_email",
            "requestor_phone",
            "requestor_id_number",
            "consent_granted",
            "consent_granted_at",
            "official_search_fee",
            "service_fee",
            "total_amount",
            "payment_reference",
            "payment_confirmed",
            "payment_confirmed_at",
            "official_certificate_url",
            "certificate_verified",
            "status",
            "submitted_at",
            "completed_at",
            "is_assisted",
            "assigned_to",
            "processing_notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "case_number",
            "total_amount",
            "payment_confirmed",
            "payment_confirmed_at",
            "certificate_verified",
            "status",
            "submitted_at",
            "completed_at",
            "created_at",
            "updated_at",
        ]


class TitleSearchRequestCreateSerializer(serializers.Serializer):
    """Serializer for creating Title Search Request."""
    
    title_number = serializers.CharField(required=True, max_length=150)
    registry_section = serializers.CharField(required=False, max_length=100, allow_blank=True)
    parcel_id = serializers.UUIDField(required=False, allow_null=True)
    plot_id = serializers.UUIDField(required=False, allow_null=True)
    requestor_name = serializers.CharField(required=True, max_length=255)
    requestor_email = serializers.EmailField(required=True)
    requestor_phone = serializers.CharField(required=True, max_length=20)
    requestor_id_number = serializers.CharField(required=False, max_length=50, allow_blank=True)
    consent_granted = serializers.BooleanField(required=True)
    
    def validate(self, attrs):
        """Validate that either parcel_id or plot_id is provided."""
        if not attrs.get("parcel_id") and not attrs.get("plot_id"):
            raise serializers.ValidationError(
                "Either parcel_id or plot_id must be provided"
            )
        return attrs


class TitleSearchCaseSerializer(serializers.ModelSerializer):
    """Serializer for Title Search Case."""
    
    search_request = TitleSearchRequestSerializer(read_only=True)
    
    class Meta:
        model = TitleSearchCase
        fields = [
            "id",
            "search_request",
            "case_status",
            "opened_at",
            "closed_at",
            "internal_notes",
        ]
        read_only_fields = ["id", "opened_at", "closed_at"]


class TitleSearchAuditEventSerializer(serializers.ModelSerializer):
    """Serializer for Title Search Audit Events."""
    
    class Meta:
        model = TitleSearchAuditEvent
        fields = [
            "id",
            "search_request",
            "action_type",
            "action_details",
            "performed_by",
            "performed_at",
            "ip_address",
            "user_agent",
        ]
        read_only_fields = ["id", "performed_at"]


