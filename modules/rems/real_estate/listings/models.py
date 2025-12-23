import uuid
from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _

class Category(models.Model):
    """Primary category for listings (Residential, Commercial, etc.)"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)
    
    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']
        app_label = "listings"

class SubCategory(models.Model):
    """Secondary classification for listings"""
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='subcategories')
    
    def __str__(self):
        return f"{self.category.name} - {self.name}"

    class Meta:
        verbose_name_plural = "Subcategories"
        unique_together = ('name', 'category')
        ordering = ['category__name', 'name']
        app_label = "listings"

class Location(models.Model):
    """Geographical location hierarchy"""
    name = models.CharField(max_length=100)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children')
    gps_coordinates = models.CharField(max_length=100, blank=True)
    google_place_id = models.CharField(max_length=255, blank=True, db_index=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, db_index=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, db_index=True)
    level = models.PositiveSmallIntegerField(help_text="0=Country, 1=County, 2=Constituency, 3=Ward, 4=Area")
    
    def __str__(self):
        return self.name

    class Meta:
        ordering = ['level', 'name']
        app_label = "listings"

class InventoryItem(models.Model):
    """Core inventory item that can be listed for sale/rent"""
    class TenureType(models.TextChoices):
        FREEHOLD = 'freehold', _('Freehold')
        LEASEHOLD = 'leasehold', _('Leasehold')
        COMMONHOLD = 'commonhold', _('Commonhold')
        STRATA = 'strata', _('Strata Title')
    
    title_reference = models.CharField(max_length=100, unique=True, help_text="Official title deed number")
    location = models.ForeignKey(Location, on_delete=models.PROTECT)
    size_sqm = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0.01)])
    tenure_type = models.CharField(max_length=20, choices=TenureType.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    metadata = models.JSONField(default=dict, blank=True)  # For flexible additional attributes
    
    def __str__(self):
        return f"{self.title_reference} - {self.size_sqm} sqm"

    class Meta:
        app_label = "listings"

class Listing(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        READY_REVIEW = "ready_review", "Ready for Review"
        APPROVED = "approved", "Approved"
        PUBLISHED = "published", "Published"
        UNPUBLISHED = "unpublished", "Unpublished"
        EXPIRED = "expired", "Expired"
        RETIRED = "retired", "Retired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    public_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    plot = models.OneToOneField('properties.Plot', on_delete=models.CASCADE, related_name="listing")
    category = models.CharField(max_length=50, choices=[
        ('residential', 'Residential'),
        ('commercial', 'Commercial'),
        ('agribusiness', 'Agribusiness'),
        ('industrial', 'Industrial'),
        ('mixed_use', 'Mixed Use'),
        ('hospitality_leisure', 'Hospitality and Leisure'),
        ('institutional', 'Institutional'),
        ('land_banking', 'Land Banking'),
        ('development_ready', 'Development Ready Subdivision'),
    ])
    tenure = models.CharField(max_length=50)
    zoning = models.CharField(max_length=50)
    serviced = models.BooleanField(default=False)
    topography = models.CharField(max_length=50)
    access = models.CharField(max_length=50)
    risk_profile = models.CharField(max_length=50)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    visibility = models.CharField(
        max_length=20,
        choices=[("public", "Public"), ("internal", "Internal"), ("archived", "Archived")],
        default="internal",
    )
    effective_state = models.CharField(max_length=50, db_index=True, default="draft")
    price = models.DecimalField(max_digits=15, decimal_places=2)
    pricing_version = models.PositiveIntegerField(default=1)
    media = models.JSONField(default=list)  # List of file IDs
    due_diligence_flags = models.JSONField(default=dict)  # Dict of flags/evidence
    readiness_evidence = models.JSONField(default=dict, blank=True)
    readiness_checked_at = models.DateTimeField(null=True, blank=True)
    canonical_url = models.URLField(max_length=500, unique=True, null=True, blank=True)
    search_index_version = models.PositiveIntegerField(default=1)
    published_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='created_listings')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Listing for {self.plot}"

    class Meta:
        app_label = "listings"

class ListingMedia(models.Model):
    """Media files associated with a listing"""
    class MediaType(models.TextChoices):
        IMAGE = 'image', _('Image')
        VIDEO = 'video', _('Video')
        DOCUMENT = 'document', _('Document')
        FLOOR_PLAN = 'floor_plan', _('Floor Plan')
        TITLE_DEED = 'title_deed', _('Title Deed')
    
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='media_files')
    file = models.FileField(upload_to='listings/media/')
    media_type = models.CharField(max_length=20, choices=MediaType.choices)
    caption = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    metadata = models.JSONField(default=dict, blank=True)  # For EXIF data, dimensions, etc.
    
    def __str__(self):
        return f"{self.get_media_type_display()} for {self.listing}"

    class Meta:
        app_label = "listings"

class ListingPriceHistory(models.Model):
    """Tracks price changes for listings"""
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='price_history')
    old_price = models.DecimalField(max_digits=15, decimal_places=2)
    new_price = models.DecimalField(max_digits=15, decimal_places=2)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    changed_at = models.DateTimeField(auto_now_add=True)
    reason = models.TextField(blank=True)
    
    class Meta:
        verbose_name_plural = "Listing price history"
        ordering = ['-changed_at']
        app_label = "listings"

class ListingStatusHistory(models.Model):
    """Tracks status changes for listings"""
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='status_history')
    old_status = models.CharField(max_length=20, choices=Listing.Status.choices, blank=True)
    new_status = models.CharField(max_length=20, choices=Listing.Status.choices)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    changed_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
    checklist_snapshot = models.JSONField(default=dict, blank=True)
    
    class Meta:
        verbose_name_plural = "Listing status history"
        ordering = ['-changed_at']
        app_label = "listings"

class PaymentPlan(models.Model):
    """Payment plan options for listings"""
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    terms = models.JSONField(help_text="Structured payment terms and schedule")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name

    class Meta:
        app_label = "listings"

class ListingPaymentPlan(models.Model):
    """Links listings to available payment plans"""
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='payment_plans')
    payment_plan = models.ForeignKey(PaymentPlan, on_delete=models.PROTECT)
    is_active = models.BooleanField(default=True)
    terms_override = models.JSONField(blank=True, default=dict, help_text="Custom terms that override the default payment plan")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('listing', 'payment_plan')
        ordering = ['created_at']
        app_label = "listings"

class DemandScore(models.Model):
    """Tracks demand metrics for listings"""
    listing = models.OneToOneField(Listing, on_delete=models.CASCADE, related_name='demand_score')
    score = models.FloatField(default=0.0, help_text="Calculated demand score (0-1)")
    last_updated = models.DateTimeField(auto_now=True)
    metrics = models.JSONField(default=dict, help_text="Detailed metrics used to calculate the score")
    
    def __str__(self):
        return f"{self.listing}: {self.score:.2f}"
    
    class Meta:
        indexes = [
            models.Index(fields=['score', 'last_updated']),
        ]
        app_label = "listings"


class ListingVersion(models.Model):
    """Snapshot of listing at publication/visibility changes."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="versions")
    data = models.JSONField(default=dict, blank=True)
    visibility = models.CharField(max_length=20, choices=[("public", "Public"), ("internal", "Internal"), ("archived", "Archived")])
    publication_state = models.CharField(max_length=20, blank=True)
    version_no = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        db_table = "listing_versions"
        ordering = ["-created_at"]
        app_label = "listings"


class LandingPageVariant(models.Model):
    """Immutable landing page variant with tracking templates for attribution."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="landing_variants")
    canonical_url = models.URLField(max_length=500)
    variant_url = models.URLField(max_length=500, unique=True)
    utm_source = models.CharField(max_length=255, blank=True)
    utm_medium = models.CharField(max_length=255, blank=True)
    utm_campaign = models.CharField(max_length=255, blank=True)
    utm_content = models.CharField(max_length=255, blank=True)
    utm_term = models.CharField(max_length=255, blank=True)
    gclid_template = models.CharField(max_length=255, blank=True)
    fbclid_template = models.CharField(max_length=255, blank=True)
    tracking_template = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "landing_page_variants"
        indexes = [
            models.Index(fields=["listing", "created_at"]),
        ]
        app_label = "listings"
