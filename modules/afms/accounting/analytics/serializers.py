from rest_framework import serializers
from typing import Optional, Dict, Any


class FacebookCAPIUserDataSerializer(serializers.Serializer):
    """Serializer for user data in Facebook CAPI events."""
    
    email = serializers.EmailField(required=False, allow_blank=True, allow_null=True)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=20)
    first_name = serializers.CharField(required=False, allow_blank=True, max_length=100)
    last_name = serializers.CharField(required=False, allow_blank=True, max_length=100)
    city = serializers.CharField(required=False, allow_blank=True, max_length=100)
    state = serializers.CharField(required=False, allow_blank=True, max_length=100)
    zip_code = serializers.CharField(required=False, allow_blank=True, max_length=20)
    country = serializers.CharField(required=False, allow_blank=True, max_length=100)
    client_ip_address = serializers.IPAddressField(required=False, allow_null=True)
    client_user_agent = serializers.CharField(required=False, allow_blank=True)
    fbc = serializers.CharField(required=False, allow_blank=True, help_text="Facebook Click ID")
    fbp = serializers.CharField(required=False, allow_blank=True, help_text="Facebook Browser ID")


class FacebookCAPICustomDataSerializer(serializers.Serializer):
    """Serializer for custom data in Facebook CAPI events."""
    
    currency = serializers.CharField(required=False, allow_blank=True, max_length=3, default="USD")
    value = serializers.DecimalField(required=False, max_digits=10, decimal_places=2, allow_null=True)
    content_name = serializers.CharField(required=False, allow_blank=True, max_length=255)
    content_category = serializers.CharField(required=False, allow_blank=True, max_length=255)
    content_ids = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        allow_empty=True,
    )
    content_type = serializers.CharField(required=False, allow_blank=True, max_length=50)
    order_id = serializers.CharField(required=False, allow_blank=True, max_length=255)
    num_items = serializers.IntegerField(required=False, min_value=0, allow_null=True)


class FacebookCAPIEventSerializer(serializers.Serializer):
    """Serializer for Facebook Conversions API event data."""
    
    event_name = serializers.CharField(
        max_length=255,
        help_text="Event name (e.g., 'Purchase', 'Lead', 'PageView', 'AddToCart')",
    )
    event_time = serializers.IntegerField(
        required=False,
        help_text="Unix timestamp in seconds (defaults to current time if not provided)",
    )
    event_source_url = serializers.URLField(
        required=False,
        allow_blank=True,
        help_text="URL where the event occurred",
    )
    action_source = serializers.ChoiceField(
        choices=[
            ("website", "Website"),
            ("email", "Email"),
            ("app", "App"),
            ("phone_call", "Phone Call"),
            ("chat", "Chat"),
            ("physical_store", "Physical Store"),
            ("system_generated", "System Generated"),
            ("other", "Other"),
        ],
        default="website",
        required=False,
    )
    user_data = FacebookCAPIUserDataSerializer(required=False)
    custom_data = FacebookCAPICustomDataSerializer(required=False)
    test_event_code = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Test event code for testing (optional)",
    )
    
    def validate_event_name(self, value):
        """Validate event name is a standard Facebook event."""
        standard_events = [
            "PageView",
            "ViewContent",
            "Search",
            "AddToCart",
            "InitiateCheckout",
            "AddPaymentInfo",
            "Purchase",
            "Lead",
            "CompleteRegistration",
            "Contact",
            "Schedule",
            "FindLocation",
            "Subscribe",
            "StartTrial",
            "AddToWishlist",
            "Subscribe",
        ]
        
        # Allow custom events (must start with lowercase)
        if value not in standard_events and value[0].isupper():
            raise serializers.ValidationError(
                f"Custom events must start with lowercase. Standard events: {', '.join(standard_events)}"
            )
        
        return value


class GA4EventParamSerializer(serializers.Serializer):
    """Serializer for GA4 event parameters."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Allow dynamic field names for event parameters
        self.fields = serializers.DictField(
            child=serializers.CharField(),
            allow_empty=True,
        )


class GA4UserPropertySerializer(serializers.Serializer):
    """Serializer for GA4 user properties."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields = serializers.DictField(
            child=serializers.CharField(),
            allow_empty=True,
        )


class GA4EventSerializer(serializers.Serializer):
    """Serializer for GA4 Measurement Protocol event."""
    
    client_id = serializers.CharField(
        max_length=100,
        help_text="Client ID (required for user identification)",
    )
    event_name = serializers.CharField(
        max_length=40,
        help_text="Event name (must start with letter, max 40 chars, alphanumeric and underscores only)",
    )
    event_params = serializers.DictField(
        required=False,
        allow_empty=True,
        child=serializers.CharField(allow_blank=True),
        help_text="Event parameters (key-value pairs)",
    )
    user_id = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=256,
        help_text="User ID (for logged-in users)",
    )
    user_properties = serializers.DictField(
        required=False,
        allow_empty=True,
        child=serializers.CharField(allow_blank=True),
        help_text="User properties (key-value pairs)",
    )
    timestamp_micros = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=0,
        help_text="Event timestamp in microseconds",
    )
    debug_mode = serializers.BooleanField(
        required=False,
        default=False,
        help_text="Enable debug mode for validation",
    )
    
    def validate_event_name(self, value):
        """Validate event name according to GA4 requirements."""
        from .ga4_measurement import validate_event_name
        
        if not validate_event_name(value):
            raise serializers.ValidationError(
                "Event name must start with a letter, be 40 characters or fewer, "
                "and contain only letters, numbers, and underscores. "
                "Cannot start with 'google_' or 'firebase_'."
            )
        
        return value
    
    def validate_client_id(self, value):
        """Validate client ID format."""
        if not value or len(value.strip()) == 0:
            raise serializers.ValidationError("Client ID is required and cannot be empty.")
        return value.strip()


class GA4BatchEventSerializer(serializers.Serializer):
    """Serializer for batch GA4 events."""
    
    client_id = serializers.CharField(
        max_length=100,
        help_text="Client ID (required for user identification)",
    )
    events = serializers.ListField(
        child=serializers.DictField(),
        min_length=1,
        max_length=25,  # GA4 allows up to 25 events per batch
        help_text="Array of events (max 25 events per batch)",
    )
    user_id = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=256,
        help_text="User ID (for logged-in users)",
    )
    user_properties = serializers.DictField(
        required=False,
        allow_empty=True,
        child=serializers.CharField(allow_blank=True),
        help_text="User properties (key-value pairs)",
    )
    debug_mode = serializers.BooleanField(
        required=False,
        default=False,
        help_text="Enable debug mode for validation",
    )
    
    def validate_events(self, value):
        """Validate events array."""
        if not value:
            raise serializers.ValidationError("At least one event is required.")
        
        for event in value:
            if "name" not in event:
                raise serializers.ValidationError("Each event must have a 'name' field.")
            
            event_name = event["name"]
            from .ga4_measurement import validate_event_name
            
            if not validate_event_name(event_name):
                raise serializers.ValidationError(
                    f"Invalid event name: {event_name}. Must start with letter, max 40 chars."
                )
        
        return value
    
    def validate_client_id(self, value):
        """Validate client ID format."""
        if not value or len(value.strip()) == 0:
            raise serializers.ValidationError("Client ID is required and cannot be empty.")
        return value.strip()


class DailyKPISerializer(serializers.ModelSerializer):
    """Serializer for Daily KPI model."""
    
    conversion_rate = serializers.DecimalField(max_digits=5, decimal_places=2, coerce_to_string=False)
    consent_rate = serializers.DecimalField(max_digits=5, decimal_places=2, coerce_to_string=False)
    
    class Meta:
        from .models import DailyKPI
        model = DailyKPI
        fields = [
            "date",
            "total_leads",
            "new_leads",
            "conversions",
            "conversion_rate",
            "total_consents",
            "granted_consents",
            "consent_rate",
            "active_users",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class DashboardMetricsSerializer(serializers.Serializer):
    """Serializer for dashboard metrics response."""
    
    date_range = serializers.DictField(read_only=True)
    summary = serializers.DictField(read_only=True)
    daily_metrics = DailyKPISerializer(many=True, read_only=True)
    period_summary = serializers.DictField(read_only=True)
