from django.db import models
from django.utils import timezone
from django.contrib.auth import get_user_model
from .validators import validate_email, validate_phone_number, validate_lead_source

User = get_user_model()


class SoftDeleteManager(models.Manager):
    """Custom manager that excludes soft-deleted objects."""
    
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)
    
    def with_deleted(self):
        """Return queryset including soft-deleted objects."""
        return super().get_queryset()
    
    def deleted_only(self):
        """Return queryset with only soft-deleted objects."""
        return super().get_queryset().filter(is_deleted=True)


class Company(models.Model):
    """Company model for CRM system."""
    
    name = models.CharField(max_length=255, unique=True)
    website = models.URLField(blank=True, null=True)
    industry = models.CharField(max_length=100, blank=True)
    employee_count = models.PositiveIntegerField(blank=True, null=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    phone = models.CharField(
        max_length=20,
        blank=True,
        validators=[validate_phone_number],
        help_text="Phone number (formats: +1234567890, (123) 456-7890, 123-456-7890)",
    )
    email = models.EmailField(
        blank=True,
        validators=[validate_email],
        help_text="Valid email address",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    objects = SoftDeleteManager()
    all_objects = models.Manager()  # Manager to access all objects including deleted
    
    class Meta:
        verbose_name = "Company"
        verbose_name_plural = "Companies"
        ordering = ["-created_at"]
        app_label = "leads"
    
    def __str__(self):
        return self.name
    
    def soft_delete(self):
        """Soft delete the company."""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save()
    
    def restore(self):
        """Restore a soft-deleted company."""
        self.is_deleted = False
        self.deleted_at = None
        self.save()


class Campaign(models.Model):
    """Campaign model for tracking marketing campaigns."""
    
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    campaign_type = models.CharField(
        max_length=50,
        choices=[
            ("email", "Email"),
            ("social", "Social Media"),
            ("webinar", "Webinar"),
            ("event", "Event"),
            ("content", "Content Marketing"),
            ("paid_ad", "Paid Advertising"),
            ("referral", "Referral"),
            ("other", "Other"),
        ],
        default="other",
    )
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    budget = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=[
            ("planning", "Planning"),
            ("active", "Active"),
            ("paused", "Paused"),
            ("completed", "Completed"),
            ("cancelled", "Cancelled"),
        ],
        default="planning",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    objects = SoftDeleteManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = "Campaign"
        verbose_name_plural = "Campaigns"
        ordering = ["-created_at"]
        app_label = "leads"
    
    def __str__(self):
        return self.name
    
    def soft_delete(self):
        """Soft delete the campaign."""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save()
    
    def restore(self):
        """Restore a soft-deleted campaign."""
        self.is_deleted = False
        self.deleted_at = None
        self.save()


class Lead(models.Model):
    """Lead model for CRM system."""
    
    CONSENT_STATUS_CHOICES = [
        ("pending", "Pending"),
        ("granted", "Granted"),
        ("revoked", "Revoked"),
        ("expired", "Expired"),
    ]
    
    LEAD_SOURCE_CHOICES = [
        ("website", "Website"),
        ("social_media", "Social Media"),
        ("email", "Email Campaign"),
        ("referral", "Referral"),
        ("cold_call", "Cold Call"),
        ("event", "Event"),
        ("webinar", "Webinar"),
        ("partner", "Partner"),
        ("other", "Other"),
    ]
    
    name = models.CharField(max_length=255)
    email = models.EmailField(
        validators=[validate_email],
        help_text="Valid email address",
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        validators=[validate_phone_number],
        help_text="Phone number (formats: +1234567890, (123) 456-7890, 123-456-7890)",
    )
    company = models.ForeignKey(
        Company,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="leads",
    )
    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="leads",
    )
    customer = models.ForeignKey(
        "sales.Customer",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="leads",
    )
    parcel = models.ForeignKey(
        "properties.Parcel",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="leads",
    )
    lead_source = models.CharField(
        max_length=50,
        choices=LEAD_SOURCE_CHOICES,
        default="other",
        validators=[validate_lead_source],
        help_text="Source where the lead originated",
    )
    consent_status = models.CharField(
        max_length=20,
        choices=CONSENT_STATUS_CHOICES,
        default="pending",
    )
    notes = models.TextField(blank=True)
    gclid = models.CharField(
        max_length=255,
        blank=True,
        db_index=True,
        help_text="Google Click ID (GCLID) for conversion tracking",
    )
    hubspot_contact_id = models.CharField(
        max_length=100,
        blank=True,
        db_index=True,
        help_text="HubSpot contact ID for syncing",
    )
    synced_to_google_ads = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Whether conversion has been sent to Google Ads",
    )
    google_ads_conversion_error = models.TextField(
        blank=True,
        help_text="Error message if Google Ads conversion upload failed",
    )
    google_ads_converted_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp when conversion was sent to Google Ads",
    )
    synced_to_hubspot = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Whether this lead has been synced to HubSpot",
    )
    hubspot_sync_error = models.TextField(
        blank=True,
        help_text="Error message if HubSpot sync failed",
    )
    hubspot_synced_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp when lead was last synced to HubSpot",
    )
    status = models.CharField(
        max_length=50,
        choices=[
            ("new", "NEW"),
            ("contacted", "CONTACTED"),
            ("qualified", "QUALIFIED"),
            ("unqualified", "UNQUALIFIED"),
            ("site_visit", "SITE_VISIT"),
            ("converted", "CONVERTED"),
        ],
        default="new",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    objects = SoftDeleteManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = "Lead"
        verbose_name_plural = "Leads"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["status"]),
            models.Index(fields=["consent_status"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["hubspot_contact_id"]),
            models.Index(fields=["synced_to_hubspot"]),
            models.Index(fields=["synced_to_hubspot", "created_at"]),
            models.Index(fields=["gclid"]),
            models.Index(fields=["status", "synced_to_google_ads"]),
            models.Index(fields=["status", "gclid"]),
        ]
        app_label = "leads"
    
    def __str__(self):
        return f"{self.name} ({self.email})"
    
    def soft_delete(self):
        """Soft delete the lead."""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save()
    
    def restore(self):
        """Restore a soft-deleted lead."""
        self.is_deleted = False
        self.deleted_at = None
        self.save()
    
    @property
    def full_name(self):
        """Return the full name of the lead."""
        return self.name


class WebhookLog(models.Model):
    """Model for logging webhook requests."""
    
    WEBHOOK_SOURCE_CHOICES = [
        ("hubspot", "HubSpot"),
        ("salesforce", "Salesforce"),
        ("pipedrive", "Pipedrive"),
        ("zapier", "Zapier"),
        ("other", "Other"),
    ]
    
    source = models.CharField(
        max_length=50,
        choices=WEBHOOK_SOURCE_CHOICES,
        help_text="Source of the webhook",
    )
    event_type = models.CharField(
        max_length=100,
        help_text="Type of webhook event",
    )
    payload = models.JSONField(
        default=dict,
        help_text="Webhook payload data",
    )
    signature = models.CharField(
        max_length=255,
        blank=True,
        help_text="Webhook signature for verification",
    )
    signature_valid = models.BooleanField(
        default=False,
        help_text="Whether the signature was valid",
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP address of the webhook sender",
    )
    user_agent = models.TextField(
        blank=True,
        help_text="User agent string",
    )
    processed = models.BooleanField(
        default=False,
        help_text="Whether the webhook was processed successfully",
    )
    error_message = models.TextField(
        blank=True,
        help_text="Error message if processing failed",
    )
    lead_updated = models.ForeignKey(
        Lead,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="webhook_logs",
        help_text="Lead that was updated by this webhook",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Webhook Log"
        verbose_name_plural = "Webhook Logs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["source", "-created_at"]),
            models.Index(fields=["event_type", "-created_at"]),
            models.Index(fields=["processed", "-created_at"]),
        ]
        app_label = "leads"
    
    def __str__(self):
        return f"{self.get_source_display()} - {self.event_type} ({self.created_at.strftime('%Y-%m-%d %H:%M')})"
