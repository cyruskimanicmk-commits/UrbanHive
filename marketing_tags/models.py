"""
Marketing tag configuration models.
"""
import re
from django.db import models
from django.core.validators import RegexValidator
from django.utils import timezone
from django.core.exceptions import ValidationError


class MarketingTagConfig(models.Model):
    """
    Model to manage marketing tag configurations for different environments.
    
    Supports multiple environments (dev, staging, prod) and various
    marketing tag types (GTM, Facebook Pixel, Google Ads, etc.).
    """
    
    ENVIRONMENT_CHOICES = [
        ("development", "Development"),
        ("staging", "Staging"),
        ("production", "Production"),
    ]
    
    TAG_TYPE_CHOICES = [
        ("gtm", "Google Tag Manager"),
        ("facebook_pixel", "Facebook Pixel"),
        ("google_ads", "Google Ads"),
        ("google_analytics", "Google Analytics"),
        ("linkedin_insight", "LinkedIn Insight Tag"),
        ("twitter_pixel", "Twitter Pixel"),
        ("tiktok_pixel", "TikTok Pixel"),
        ("pinterest_pixel", "Pinterest Pixel"),
        ("segment", "Segment"),
        ("hotjar", "Hotjar"),
        ("mixpanel", "Mixpanel"),
        ("amplitude", "Amplitude"),
        ("custom", "Custom Tag"),
    ]
    
    # Basic Information
    name = models.CharField(
        max_length=255,
        help_text="Descriptive name for this tag configuration (e.g., 'GTM Production')",
    )
    tag_type = models.CharField(
        max_length=50,
        choices=TAG_TYPE_CHOICES,
        help_text="Type of marketing tag",
    )
    environment = models.CharField(
        max_length=20,
        choices=ENVIRONMENT_CHOICES,
        db_index=True,
        help_text="Environment this configuration applies to",
    )
    
    # Tag Configuration
    container_id = models.CharField(
        max_length=100,
        blank=True,
        help_text="GTM Container ID (e.g., 'GTM-XXXXXXX') or tag ID",
        validators=[
            RegexValidator(
                regex=r'^[A-Z0-9-]+$',
                message="Container ID must contain only uppercase letters, numbers, and hyphens",
            )
        ],
    )
    pixel_id = models.CharField(
        max_length=100,
        blank=True,
        help_text="Pixel ID (Facebook, LinkedIn, etc.)",
    )
    tracking_id = models.CharField(
        max_length=100,
        blank=True,
        help_text="Tracking ID (Google Analytics, Google Ads, etc.)",
    )
    api_key = models.CharField(
        max_length=255,
        blank=True,
        help_text="API Key (Segment, Mixpanel, etc.)",
    )
    measurement_id = models.CharField(
        max_length=100,
        blank=True,
        help_text="Measurement ID (GA4, etc.)",
    )
    
    # Custom Configuration
    custom_config = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional custom configuration as JSON",
    )
    
    # Script URLs (for custom tags)
    script_url = models.URLField(
        blank=True,
        help_text="URL to external script file",
    )
    script_code = models.TextField(
        blank=True,
        help_text="Inline script code (for custom tags)",
    )
    
    # Status and Metadata
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Whether this configuration is active",
    )
    priority = models.IntegerField(
        default=0,
        help_text="Priority order (higher numbers load first). Use for tag load ordering.",
    )
    notes = models.TextField(
        blank=True,
        help_text="Internal notes about this configuration",
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        "accounts.CustomUser",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_tag_configs",
        help_text="User who created this configuration",
    )
    updated_by = models.ForeignKey(
        "accounts.CustomUser",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_tag_configs",
        help_text="User who last updated this configuration",
    )
    
    class Meta:
        verbose_name = "Marketing Tag Configuration"
        verbose_name_plural = "Marketing Tag Configurations"
        ordering = ["environment", "-priority", "tag_type", "name"]
        # Note: Allow multiple configurations per tag_type/environment
        # but only one active at a time (enforced at application level)
        constraints = [
            models.UniqueConstraint(
                fields=["tag_type", "environment"],
                condition=models.Q(is_active=True),
                name="unique_active_tag_per_env",
            ),
        ]
        indexes = [
            models.Index(fields=["environment", "is_active"]),
            models.Index(fields=["tag_type", "environment"]),
            models.Index(fields=["is_active", "priority"]),
        ]
    
    def __str__(self):
        return f"{self.get_tag_type_display()} - {self.get_environment_display()} ({self.name})"
    
    def clean(self):
        """Validate the model before saving."""
        super().clean()
        
        # Validate that at least one identifier is provided based on tag type
        tag_type_requirements = {
            "gtm": ["container_id"],
            "facebook_pixel": ["pixel_id"],
            "google_ads": ["tracking_id"],
            "google_analytics": ["tracking_id", "measurement_id"],
            "linkedin_insight": ["pixel_id"],
            "twitter_pixel": ["pixel_id"],
            "tiktok_pixel": ["pixel_id"],
            "pinterest_pixel": ["pixel_id"],
            "segment": ["api_key"],
            "hotjar": ["tracking_id"],
            "mixpanel": ["api_key"],
            "amplitude": ["api_key"],
        }
        
        required_fields = tag_type_requirements.get(self.tag_type, [])
        has_required = False
        
        for field in required_fields:
            if getattr(self, field, None):
                has_required = True
                break
        
        # For custom tags, require either script_url or script_code
        if self.tag_type == "custom":
            if not self.script_url and not self.script_code:
                raise ValidationError(
                    "Custom tags must have either a script URL or script code."
                )
            has_required = True
        
        if not has_required and required_fields:
            raise ValidationError(
                f"{self.get_tag_type_display()} requires one of: {', '.join(required_fields)}"
            )
        
        # Validate GTM container ID format
        if self.tag_type == "gtm" and self.container_id:
            if not re.match(r'^GTM-[A-Z0-9]+$', self.container_id):
                raise ValidationError(
                    "GTM Container ID must be in format 'GTM-XXXXXXX' (uppercase letters and numbers)"
                )
    
    def save(self, *args, **kwargs):
        """Override save to run clean validation."""
        self.full_clean()
        super().save(*args, **kwargs)
    
    def get_tag_id(self) -> str:
        """
        Get the appropriate tag identifier based on tag type.
        
        Returns:
            Tag ID string (container_id, pixel_id, tracking_id, etc.)
        """
        tag_type_field_map = {
            "gtm": "container_id",
            "facebook_pixel": "pixel_id",
            "google_ads": "tracking_id",
            "google_analytics": "measurement_id",
            "linkedin_insight": "pixel_id",
            "twitter_pixel": "pixel_id",
            "tiktok_pixel": "pixel_id",
            "pinterest_pixel": "pixel_id",
            "segment": "api_key",
            "hotjar": "tracking_id",
            "mixpanel": "api_key",
            "amplitude": "api_key",
        }
        
        field_name = tag_type_field_map.get(self.tag_type, "container_id")
        return getattr(self, field_name, "") or ""
    
    def is_valid(self) -> bool:
        """Check if this configuration is valid."""
        try:
            self.clean()
            return True
        except ValidationError:
            return False
    
    @property
    def display_id(self) -> str:
        """Get display-friendly tag ID."""
        tag_id = self.get_tag_id()
        if tag_id:
            return tag_id
        
        # Fallback to other fields
        if self.container_id:
            return self.container_id
        if self.pixel_id:
            return self.pixel_id
        if self.tracking_id:
            return self.tracking_id
        if self.measurement_id:
            return self.measurement_id
        if self.api_key:
            return f"{self.api_key[:10]}..." if len(self.api_key) > 10 else self.api_key
        
        return "Not configured"

