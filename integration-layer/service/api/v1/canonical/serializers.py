"""Serializers for canonical registry endpoints."""
from rest_framework import serializers


class CanonicalEntitySerializer(serializers.Serializer):
    entity_type = serializers.ChoiceField(
        choices=[
            "LISTING",
            "PLOT",
            "DEAL",
            "CUSTOMER",
            "PAYMENT_SCHEDULE",
            "SCHEDULE_LINE",
            "RECEIPT",
            "INVOICE",
            "JOURNAL",
            "STATEMENT_LINE",
            "VENDOR",
            "EMPLOYEE",
            "DOCUMENT_PACK",
        ]
    )
    entity_id = serializers.UUIDField()
    source_system = serializers.CharField(max_length=50)
    metadata = serializers.DictField(child=serializers.CharField(), required=False)


class DealContextValidationSerializer(serializers.Serializer):
    deal_id = serializers.UUIDField()
    listing_id = serializers.UUIDField()
    plot_id = serializers.UUIDField()
