"""
Lead serializers.
"""
from rest_framework import serializers
from core.models.lead import Lead, LeadSource


class LeadCreateSerializer(serializers.Serializer):
    """Serializer for lead creation."""
    email = serializers.EmailField(required=True)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=20)
    first_name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    last_name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    source = serializers.ChoiceField(choices=LeadSource.choices, default=LeadSource.WEBSITE)
    
    # UTM parameters
    utm_source = serializers.CharField(required=False, allow_blank=True)
    utm_medium = serializers.CharField(required=False, allow_blank=True)
    utm_campaign = serializers.CharField(required=False, allow_blank=True)
    utm_term = serializers.CharField(required=False, allow_blank=True)
    utm_content = serializers.CharField(required=False, allow_blank=True)
    
    # Click IDs
    gclid = serializers.CharField(required=False, allow_blank=True)
    fbclid = serializers.CharField(required=False, allow_blank=True)
    
    # Consent
    consent = serializers.DictField(required=False, default=dict)
    
    # Form metadata
    form_id = serializers.CharField(required=False, allow_blank=True)
    form_name = serializers.CharField(required=False, allow_blank=True)
    session_id = serializers.CharField(required=False, allow_blank=True)


class LeadSerializer(serializers.ModelSerializer):
    """Serializer for lead representation."""
    
    class Meta:
        model = Lead
        fields = [
            "id",
            "email",
            "phone",
            "first_name",
            "last_name",
            "company",
            "source",
            "status",
            "utm_source",
            "utm_medium",
            "utm_campaign",
            "consent_status",
            "consent_granted_at",
            "consent_expires_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]





