from rest_framework import serializers
from .models import Consent


class ConsentRecordSerializer(serializers.Serializer):
    """Serializer for recording consent decisions."""
    
    consent_type = serializers.ChoiceField(
        choices=Consent.CONSENT_TYPE_CHOICES,
        help_text="Type of consent",
    )
    decision = serializers.ChoiceField(
        choices=[("accept", "Accept"), ("reject", "Reject")],
        help_text="User's consent decision: 'accept' (granted) or 'reject' (revoked)",
    )
    expires_in_days = serializers.IntegerField(
        required=False,
        min_value=1,
        allow_null=True,
        help_text="Number of days until consent expires (optional)",
    )
    metadata = serializers.JSONField(
        required=False,
        default=dict,
        help_text="Additional metadata about the consent decision",
    )
    
    def validate_consent_type(self, value):
        """Validate consent type."""
        valid_types = [choice[0] for choice in Consent.CONSENT_TYPE_CHOICES]
        if value not in valid_types:
            raise serializers.ValidationError(
                f"Invalid consent type. Valid choices: {', '.join(valid_types)}"
            )
        return value


class ConsentStatusSerializer(serializers.ModelSerializer):
    """Serializer for consent status information."""
    
    is_active = serializers.BooleanField(read_only=True)
    is_expired = serializers.BooleanField(read_only=True)
    consent_type_display = serializers.CharField(source="get_consent_type_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    
    class Meta:
        model = Consent
        fields = [
            "id",
            "consent_type",
            "consent_type_display",
            "status",
            "status_display",
            "timestamp",
            "expires_at",
            "is_active",
            "is_expired",
            "metadata",
        ]
        read_only_fields = [
            "id",
            "timestamp",
            "expires_at",
        ]


class ConsentSummarySerializer(serializers.Serializer):
    """Serializer for user consent summary."""
    
    consent_type = serializers.CharField()
    consent_type_display = serializers.CharField()
    latest_status = serializers.CharField()
    latest_status_display = serializers.CharField()
    is_active = serializers.BooleanField()
    timestamp = serializers.DateTimeField()
    expires_at = serializers.DateTimeField(allow_null=True)


class UserConsentStatusSerializer(serializers.Serializer):
    """Serializer for user's overall consent status."""
    
    user_email = serializers.EmailField(source="user.email", read_only=True)
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    consents = ConsentStatusSerializer(many=True, read_only=True)
    summary = ConsentSummarySerializer(many=True, read_only=True)

