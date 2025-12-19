"""
Serializers for Lead API endpoints.
"""
from rest_framework import serializers
from .models import Lead, Company, Campaign


class LeadSerializer(serializers.ModelSerializer):
    """Serializer for Lead model."""
    
    company_name = serializers.CharField(source="company.name", read_only=True)
    campaign_name = serializers.CharField(source="campaign.name", read_only=True)
    
    class Meta:
        model = Lead
        fields = [
            "id",
            "name",
            "email",
            "phone",
            "company",
            "company_name",
            "campaign",
            "campaign_name",
            "lead_source",
            "consent_status",
            "status",
            "notes",
            "hubspot_contact_id",
            "synced_to_hubspot",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
            "hubspot_contact_id",
            "synced_to_hubspot",
        ]


class LeadCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating Lead."""
    
    class Meta:
        model = Lead
        fields = [
            "name",
            "email",
            "phone",
            "company",
            "campaign",
            "lead_source",
            "consent_status",
            "status",
            "notes",
        ]

