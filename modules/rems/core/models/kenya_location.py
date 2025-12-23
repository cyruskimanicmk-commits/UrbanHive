"""
Kenya Location Hierarchy Model.

Stores Kenya hierarchy fields plus verified coordinates and Google Place ID
for consistency across listings, campaigns, and SEO pages.

Hierarchy: Country → County → Sub-County → Ward → Area → Locality
"""
import uuid
from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


class LocationLevel(models.TextChoices):
    """Kenya administrative hierarchy levels."""
    COUNTRY = "country", "Country"
    COUNTY = "county", "County"
    SUB_COUNTY = "sub_county", "Sub-County"
    WARD = "ward", "Ward"
    AREA = "area", "Area/Estate"
    LOCALITY = "locality", "Locality/Market"


class VerificationStatus(models.TextChoices):
    """Coordinate verification status."""
    UNVERIFIED = "unverified", "Unverified"
    PENDING = "pending", "Pending Verification"
    VERIFIED = "verified", "Verified"
    REJECTED = "rejected", "Rejected"


class KenyaLocation(models.Model):
    """
    Master location table with Kenya administrative hierarchy.
    
    Each location has verified coordinates and Google Place ID for:
    - Consistent location references across all modules
    - SEO-optimized county/sub-county pages
    - Accurate map displays on website and landing pages
    - Reliable ad targeting
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Hierarchy
    level = models.CharField(
        max_length=20,
        choices=LocationLevel.choices,
        db_index=True
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children'
    )
    
    # Names
    name = models.CharField(max_length=255, db_index=True)
    name_swahili = models.CharField(max_length=255, blank=True)
    slug = models.SlugField(max_length=255, db_index=True)
    
    # Official codes
    county_code = models.CharField(
        max_length=10,
        blank=True,
        db_index=True,
        help_text="Kenya county code (001-047)"
    )
    sub_county_code = models.CharField(max_length=20, blank=True)
    ward_code = models.CharField(max_length=30, blank=True)
    
    # Coordinates (verified)
    latitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("-90")), MaxValueValidator(Decimal("90"))]
    )
    longitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("-180")), MaxValueValidator(Decimal("180"))]
    )
    
    # Bounding box for map views
    bbox_north = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    bbox_south = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    bbox_east = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    bbox_west = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    
    # GeoJSON boundary (optional for detailed boundaries)
    boundary_geojson = models.JSONField(
        default=dict,
        blank=True,
        help_text="GeoJSON polygon for administrative boundary"
    )
    
    # Google Place reference
    google_place_id = models.CharField(
        max_length=255,
        blank=True,
        db_index=True,
        help_text="Google Places API place_id for verification"
    )
    google_place_types = models.JSONField(
        default=list,
        blank=True,
        help_text="Place types from Google Places API"
    )
    
    # Verification status
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.UNVERIFIED
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.CharField(max_length=255, blank=True)
    verification_source = models.CharField(
        max_length=100,
        blank=True,
        help_text="e.g., 'google_places', 'manual', 'government_registry'"
    )
    
    # SEO and content
    meta_title = models.CharField(max_length=255, blank=True)
    meta_description = models.TextField(blank=True)
    content = models.TextField(blank=True, help_text="SEO content for location page")
    featured_image = models.URLField(max_length=500, blank=True)
    
    # Flags
    is_active = models.BooleanField(default=True)
    has_listings = models.BooleanField(default=False, db_index=True)
    listing_count = models.PositiveIntegerField(default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "kenya_locations"
        ordering = ['level', 'name']
        unique_together = [['parent', 'name']]
        indexes = [
            models.Index(fields=['level', 'name']),
            models.Index(fields=['county_code']),
            models.Index(fields=['slug']),
            models.Index(fields=['google_place_id']),
            models.Index(fields=['latitude', 'longitude']),
            models.Index(fields=['has_listings', 'level']),
        ]
        verbose_name = "Kenya Location"
        verbose_name_plural = "Kenya Locations"
        app_label = "core"
    
    def __str__(self):
        return f"{self.name} ({self.get_level_display()})"
    
    @property
    def full_path(self) -> str:
        """Get full hierarchical path."""
        parts = [self.name]
        parent = self.parent
        while parent:
            parts.insert(0, parent.name)
            parent = parent.parent
        return " → ".join(parts)
    
    @property
    def canonical_url(self) -> str:
        """Generate canonical URL for SEO page."""
        if self.level == LocationLevel.COUNTY:
            return f"/properties/{self.slug}/"
        elif self.level == LocationLevel.SUB_COUNTY:
            county_slug = self.parent.slug if self.parent else "unknown"
            return f"/properties/{county_slug}/{self.slug}/"
        elif self.level == LocationLevel.WARD:
            if self.parent and self.parent.parent:
                county_slug = self.parent.parent.slug
                sub_county_slug = self.parent.slug
                return f"/properties/{county_slug}/{sub_county_slug}/{self.slug}/"
        return f"/locations/{self.slug}/"
    
    def get_county(self) -> "KenyaLocation":
        """Get the county for this location."""
        if self.level == LocationLevel.COUNTY:
            return self
        if self.level == LocationLevel.COUNTRY:
            return None
        parent = self.parent
        while parent and parent.level != LocationLevel.COUNTY:
            parent = parent.parent
        return parent
    
    def get_all_children(self, level: str = None):
        """Get all descendants, optionally filtered by level."""
        descendants = []
        
        def collect_children(location):
            for child in location.children.all():
                if level is None or child.level == level:
                    descendants.append(child)
                collect_children(child)
        
        collect_children(self)
        return descendants
    
    def verify_coordinates(
        self,
        latitude: Decimal,
        longitude: Decimal,
        google_place_id: str = None,
        source: str = "manual"
    ):
        """Verify and update coordinates."""
        self.latitude = latitude
        self.longitude = longitude
        self.google_place_id = google_place_id or self.google_place_id
        self.verification_status = VerificationStatus.VERIFIED
        self.verified_at = timezone.now()
        self.verification_source = source
        self.save(update_fields=[
            'latitude', 'longitude', 'google_place_id',
            'verification_status', 'verified_at', 'verification_source',
            'updated_at'
        ])
    
    def update_listing_count(self):
        """Update cached listing count."""
        from modules.rems.real_estate.listings.models import Listing
        
        count = Listing.objects.filter(
            plot__parcel__project__location=self,
            status=Listing.Status.PUBLISHED
        ).count()
        
        self.listing_count = count
        self.has_listings = count > 0
        self.save(update_fields=['listing_count', 'has_listings', 'updated_at'])


class KenyaCounty(models.Model):
    """
    Kenya's 47 counties with official codes.
    
    Read-optimized reference table for county-level operations.
    """
    
    code = models.CharField(max_length=3, primary_key=True, help_text="001-047")
    name = models.CharField(max_length=100, unique=True)
    capital = models.CharField(max_length=100, blank=True)
    location = models.OneToOneField(
        KenyaLocation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='county_ref'
    )
    
    # Statistics (cached)
    population = models.PositiveIntegerField(null=True, blank=True)
    area_km2 = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Coordinates (county center)
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    
    class Meta:
        db_table = "kenya_counties"
        ordering = ['code']
        verbose_name = "Kenya County"
        verbose_name_plural = "Kenya Counties"
        app_label = "core"
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class LocationAlias(models.Model):
    """
    Alternative names and spellings for locations.
    
    Supports search functionality with common misspellings
    and alternative names (e.g., "Nai" for "Nairobi").
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    location = models.ForeignKey(
        KenyaLocation,
        on_delete=models.CASCADE,
        related_name='aliases'
    )
    alias = models.CharField(max_length=255, db_index=True)
    alias_type = models.CharField(
        max_length=50,
        choices=[
            ('alternative', 'Alternative Name'),
            ('historical', 'Historical Name'),
            ('local', 'Local Name'),
            ('abbreviation', 'Abbreviation'),
            ('misspelling', 'Common Misspelling'),
        ],
        default='alternative'
    )
    is_primary = models.BooleanField(default=False)
    
    class Meta:
        db_table = "location_aliases"
        unique_together = [['location', 'alias']]
        indexes = [
            models.Index(fields=['alias']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.alias} → {self.location.name}"


class NearbyLandmark(models.Model):
    """
    Nearby landmarks for location context.
    
    Used for listing descriptions and search proximity features.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    location = models.ForeignKey(
        KenyaLocation,
        on_delete=models.CASCADE,
        related_name='landmarks'
    )
    name = models.CharField(max_length=255)
    landmark_type = models.CharField(
        max_length=50,
        choices=[
            ('school', 'School'),
            ('hospital', 'Hospital'),
            ('shopping', 'Shopping Center'),
            ('transport', 'Transport Hub'),
            ('government', 'Government Office'),
            ('religious', 'Religious Site'),
            ('recreational', 'Recreational'),
            ('utility', 'Utility'),
            ('other', 'Other'),
        ]
    )
    google_place_id = models.CharField(max_length=255, blank=True)
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    distance_km = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Distance from location center"
    )
    
    class Meta:
        db_table = "nearby_landmarks"
        ordering = ['distance_km', 'name']
        app_label = "core"
    
    def __str__(self):
        return f"{self.name} ({self.get_landmark_type_display()}) near {self.location.name}"









