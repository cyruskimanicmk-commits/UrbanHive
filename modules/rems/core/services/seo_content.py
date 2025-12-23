"""
SEO Content System for Kenya Counties.

Structures county and sub-county pages for all 47 Kenya counties.
Creates listing pages with clean URLs, fast load times, internal linking,
and schema markup. Generates content calendar that REMS can execute
through the approval and publishing pipeline.
"""
import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime, date, timedelta

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone
from django.utils.text import slugify

from celery import shared_task


# Kenya's 47 Counties with their sub-counties
KENYA_COUNTIES = {
    'mombasa': {
        'name': 'Mombasa',
        'sub_counties': ['Mvita', 'Nyali', 'Likoni', 'Kisauni', 'Jomvu', 'Changamwe'],
        'coordinates': {'lat': -4.0435, 'lng': 39.6682}
    },
    'kwale': {
        'name': 'Kwale',
        'sub_counties': ['Msambweni', 'Lungalunga', 'Kinango', 'Matuga'],
        'coordinates': {'lat': -4.1816, 'lng': 39.4521}
    },
    'kilifi': {
        'name': 'Kilifi',
        'sub_counties': ['Kilifi North', 'Kilifi South', 'Kaloleni', 'Rabai', 'Ganze', 'Malindi', 'Magarini'],
        'coordinates': {'lat': -3.6305, 'lng': 39.8499}
    },
    'tana-river': {
        'name': 'Tana River',
        'sub_counties': ['Garsen', 'Galole', 'Bura'],
        'coordinates': {'lat': -1.5, 'lng': 40.0}
    },
    'lamu': {
        'name': 'Lamu',
        'sub_counties': ['Lamu East', 'Lamu West'],
        'coordinates': {'lat': -2.2696, 'lng': 40.9020}
    },
    'taita-taveta': {
        'name': 'Taita Taveta',
        'sub_counties': ['Taveta', 'Wundanyi', 'Mwatate', 'Voi'],
        'coordinates': {'lat': -3.3167, 'lng': 38.3833}
    },
    'garissa': {
        'name': 'Garissa',
        'sub_counties': ['Garissa Township', 'Balambala', 'Lagdera', 'Dadaab', 'Fafi', 'Ijara'],
        'coordinates': {'lat': -0.4536, 'lng': 39.6401}
    },
    'wajir': {
        'name': 'Wajir',
        'sub_counties': ['Wajir North', 'Wajir East', 'Wajir South', 'Wajir West', 'Eldas', 'Tarbaj'],
        'coordinates': {'lat': 1.7500, 'lng': 40.0667}
    },
    'mandera': {
        'name': 'Mandera',
        'sub_counties': ['Mandera West', 'Mandera North', 'Mandera South', 'Mandera East', 'Lafey', 'Banissa'],
        'coordinates': {'lat': 3.9167, 'lng': 41.8667}
    },
    'marsabit': {
        'name': 'Marsabit',
        'sub_counties': ['Moyale', 'North Horr', 'Saku', 'Laisamis'],
        'coordinates': {'lat': 2.3333, 'lng': 37.9833}
    },
    'isiolo': {
        'name': 'Isiolo',
        'sub_counties': ['Isiolo North', 'Isiolo South'],
        'coordinates': {'lat': 0.3556, 'lng': 37.5833}
    },
    'meru': {
        'name': 'Meru',
        'sub_counties': ['Igembe South', 'Igembe Central', 'Igembe North', 'Tigania West', 'Tigania East', 'North Imenti', 'Buuri', 'Central Imenti', 'South Imenti'],
        'coordinates': {'lat': 0.0500, 'lng': 37.6500}
    },
    'tharaka-nithi': {
        'name': 'Tharaka Nithi',
        'sub_counties': ['Maara', 'Chuka/Igambang\'ombe', 'Tharaka'],
        'coordinates': {'lat': -0.3, 'lng': 37.9}
    },
    'embu': {
        'name': 'Embu',
        'sub_counties': ['Manyatta', 'Runyenjes', 'Mbeere South', 'Mbeere North'],
        'coordinates': {'lat': -0.5333, 'lng': 37.4500}
    },
    'kitui': {
        'name': 'Kitui',
        'sub_counties': ['Mwingi North', 'Mwingi West', 'Mwingi Central', 'Kitui West', 'Kitui Rural', 'Kitui Central', 'Kitui East', 'Kitui South'],
        'coordinates': {'lat': -1.3667, 'lng': 38.0167}
    },
    'machakos': {
        'name': 'Machakos',
        'sub_counties': ['Masinga', 'Yatta', 'Kangundo', 'Matungulu', 'Kathiani', 'Mavoko', 'Machakos Town', 'Mwala'],
        'coordinates': {'lat': -1.5177, 'lng': 37.2634}
    },
    'makueni': {
        'name': 'Makueni',
        'sub_counties': ['Mbooni', 'Kilome', 'Kaiti', 'Makueni', 'Kibwezi West', 'Kibwezi East'],
        'coordinates': {'lat': -1.8, 'lng': 37.6}
    },
    'nyandarua': {
        'name': 'Nyandarua',
        'sub_counties': ['Kinangop', 'Kipipiri', 'Ol Kalou', 'Ol Joro Orok', 'Ndaragwa'],
        'coordinates': {'lat': -0.1833, 'lng': 36.5167}
    },
    'nyeri': {
        'name': 'Nyeri',
        'sub_counties': ['Tetu', 'Kieni', 'Mathira', 'Othaya', 'Mukurwe-ini', 'Nyeri Town'],
        'coordinates': {'lat': -0.4167, 'lng': 36.9500}
    },
    'kirinyaga': {
        'name': 'Kirinyaga',
        'sub_counties': ['Mwea', 'Gichugu', 'Ndia', 'Kirinyaga Central'],
        'coordinates': {'lat': -0.5, 'lng': 37.3}
    },
    'muranga': {
        'name': 'Murang\'a',
        'sub_counties': ['Kigumo', 'Kangema', 'Mathioya', 'Kahuro', 'Murang\'a South', 'Gatanga', 'Kandara'],
        'coordinates': {'lat': -0.7833, 'lng': 37.1500}
    },
    'kiambu': {
        'name': 'Kiambu',
        'sub_counties': ['Gatundu South', 'Gatundu North', 'Juja', 'Thika Town', 'Ruiru', 'Githunguri', 'Kiambu', 'Kiambaa', 'Kabete', 'Kikuyu', 'Limuru', 'Lari'],
        'coordinates': {'lat': -1.1714, 'lng': 36.8356}
    },
    'turkana': {
        'name': 'Turkana',
        'sub_counties': ['Turkana North', 'Turkana West', 'Turkana Central', 'Loima', 'Turkana South', 'Turkana East'],
        'coordinates': {'lat': 3.1167, 'lng': 35.6000}
    },
    'west-pokot': {
        'name': 'West Pokot',
        'sub_counties': ['Kapenguria', 'Sigor', 'Kacheliba', 'Pokot South'],
        'coordinates': {'lat': 1.2333, 'lng': 35.1167}
    },
    'samburu': {
        'name': 'Samburu',
        'sub_counties': ['Samburu West', 'Samburu North', 'Samburu East'],
        'coordinates': {'lat': 1.0, 'lng': 37.0}
    },
    'trans-nzoia': {
        'name': 'Trans-Nzoia',
        'sub_counties': ['Kwanza', 'Endebess', 'Saboti', 'Kiminini', 'Cherangany'],
        'coordinates': {'lat': 1.0167, 'lng': 35.0000}
    },
    'uasin-gishu': {
        'name': 'Uasin Gishu',
        'sub_counties': ['Soy', 'Turbo', 'Moiben', 'Ainabkoi', 'Kapseret', 'Kesses'],
        'coordinates': {'lat': 0.5167, 'lng': 35.2833}
    },
    'elgeyo-marakwet': {
        'name': 'Elgeyo Marakwet',
        'sub_counties': ['Marakwet East', 'Marakwet West', 'Keiyo North', 'Keiyo South'],
        'coordinates': {'lat': 0.8333, 'lng': 35.5000}
    },
    'nandi': {
        'name': 'Nandi',
        'sub_counties': ['Chesumei', 'Emgwen', 'Mosop', 'Nandi Hills', 'Aldai', 'Tinderet'],
        'coordinates': {'lat': 0.1667, 'lng': 35.1667}
    },
    'baringo': {
        'name': 'Baringo',
        'sub_counties': ['Tiaty', 'Baringo North', 'Baringo Central', 'Baringo South', 'Mogotio', 'Eldama Ravine'],
        'coordinates': {'lat': 0.4667, 'lng': 35.9667}
    },
    'laikipia': {
        'name': 'Laikipia',
        'sub_counties': ['Laikipia West', 'Laikipia East', 'Laikipia North'],
        'coordinates': {'lat': 0.3, 'lng': 36.8}
    },
    'nakuru': {
        'name': 'Nakuru',
        'sub_counties': ['Molo', 'Njoro', 'Naivasha', 'Gilgil', 'Kuresoi South', 'Kuresoi North', 'Subukia', 'Rongai', 'Bahati', 'Nakuru Town West', 'Nakuru Town East'],
        'coordinates': {'lat': -0.3031, 'lng': 36.0800}
    },
    'narok': {
        'name': 'Narok',
        'sub_counties': ['Kilgoris', 'Emurua Dikirr', 'Narok North', 'Narok East', 'Narok South', 'Narok West'],
        'coordinates': {'lat': -1.0833, 'lng': 35.8667}
    },
    'kajiado': {
        'name': 'Kajiado',
        'sub_counties': ['Kajiado North', 'Kajiado Central', 'Kajiado East', 'Kajiado West', 'Kajiado South'],
        'coordinates': {'lat': -1.8500, 'lng': 36.7833}
    },
    'kericho': {
        'name': 'Kericho',
        'sub_counties': ['Ainamoi', 'Belgut', 'Bureti', 'Kipkelion East', 'Kipkelion West', 'Sigowet/Soin'],
        'coordinates': {'lat': -0.3667, 'lng': 35.2833}
    },
    'bomet': {
        'name': 'Bomet',
        'sub_counties': ['Sotik', 'Chepalungu', 'Bomet East', 'Bomet Central', 'Konoin'],
        'coordinates': {'lat': -0.7833, 'lng': 35.3333}
    },
    'kakamega': {
        'name': 'Kakamega',
        'sub_counties': ['Lugari', 'Likuyani', 'Malava', 'Lurambi', 'Navakholo', 'Mumias West', 'Mumias East', 'Matungu', 'Butere', 'Khwisero', 'Shinyalu', 'Ikolomani'],
        'coordinates': {'lat': 0.2833, 'lng': 34.7500}
    },
    'vihiga': {
        'name': 'Vihiga',
        'sub_counties': ['Vihiga', 'Sabatia', 'Hamisi', 'Luanda', 'Emuhaya'],
        'coordinates': {'lat': 0.0833, 'lng': 34.7167}
    },
    'bungoma': {
        'name': 'Bungoma',
        'sub_counties': ['Mount Elgon', 'Sirisia', 'Kabuchai', 'Bumula', 'Kanduyi', 'Webuye East', 'Webuye West', 'Kimilili', 'Tongaren'],
        'coordinates': {'lat': 0.5695, 'lng': 34.5584}
    },
    'busia': {
        'name': 'Busia',
        'sub_counties': ['Teso North', 'Teso South', 'Nambale', 'Matayos', 'Butula', 'Funyula', 'Budalangi'],
        'coordinates': {'lat': 0.4608, 'lng': 34.1108}
    },
    'siaya': {
        'name': 'Siaya',
        'sub_counties': ['Ugenya', 'Ugunja', 'Gem', 'Bondo', 'Rarieda', 'Alego Usonga'],
        'coordinates': {'lat': 0.0667, 'lng': 34.2833}
    },
    'kisumu': {
        'name': 'Kisumu',
        'sub_counties': ['Kisumu East', 'Kisumu West', 'Kisumu Central', 'Seme', 'Nyando', 'Muhoroni', 'Nyakach'],
        'coordinates': {'lat': -0.1022, 'lng': 34.7617}
    },
    'homa-bay': {
        'name': 'Homa Bay',
        'sub_counties': ['Kasipul', 'Kabondo Kasipul', 'Karachuonyo', 'Rangwe', 'Homa Bay Town', 'Ndhiwa', 'Suba North', 'Suba South'],
        'coordinates': {'lat': -0.5167, 'lng': 34.4500}
    },
    'migori': {
        'name': 'Migori',
        'sub_counties': ['Rongo', 'Awendo', 'Suna East', 'Suna West', 'Uriri', 'Nyatike', 'Kuria West', 'Kuria East'],
        'coordinates': {'lat': -1.0634, 'lng': 34.4731}
    },
    'kisii': {
        'name': 'Kisii',
        'sub_counties': ['Bonchari', 'South Mugirango', 'Bomachoge Borabu', 'Bobasi', 'Bomachoge Chache', 'Nyaribari Masaba', 'Nyaribari Chache', 'Kitutu Chache North', 'Kitutu Chache South'],
        'coordinates': {'lat': -0.6698, 'lng': 34.7675}
    },
    'nyamira': {
        'name': 'Nyamira',
        'sub_counties': ['Kitutu Masaba', 'West Mugirango', 'North Mugirango', 'Borabu'],
        'coordinates': {'lat': -0.5667, 'lng': 34.9333}
    },
    'nairobi': {
        'name': 'Nairobi',
        'sub_counties': ['Westlands', 'Dagoretti North', 'Dagoretti South', 'Langata', 'Kibra', 'Roysambu', 'Kasarani', 'Ruaraka', 'Embakasi South', 'Embakasi North', 'Embakasi Central', 'Embakasi East', 'Embakasi West', 'Makadara', 'Kamukunji', 'Starehe', 'Mathare'],
        'coordinates': {'lat': -1.2921, 'lng': 36.8219}
    },
}


class LocationPage(models.Model):
    """
    SEO-optimized location pages for counties and sub-counties.
    """
    
    LEVEL_CHOICES = [
        ('county', 'County'),
        ('subcounty', 'Sub-County'),
        ('ward', 'Ward'),
        ('area', 'Area/Neighborhood'),
    ]
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('review', 'In Review'),
        ('approved', 'Approved'),
        ('published', 'Published'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Hierarchy
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children')
    
    # Location Data
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, db_index=True)
    canonical_url = models.URLField(max_length=500, unique=True)
    
    # Coordinates
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    
    # SEO Content
    title = models.CharField(max_length=70, help_text="Page title (max 70 chars)")
    meta_description = models.CharField(max_length=160, blank=True, help_text="Meta description (max 160 chars)")
    h1_heading = models.CharField(max_length=100, blank=True)
    
    # Page Content
    intro_content = models.TextField(blank=True, help_text="Introduction paragraph")
    main_content = models.TextField(blank=True, help_text="Main page content (HTML)")
    area_highlights = models.JSONField(default=list, blank=True, help_text="Key area highlights")
    amenities = models.JSONField(default=list, blank=True, help_text="Nearby amenities")
    investment_reasons = models.JSONField(default=list, blank=True, help_text="Reasons to invest")
    
    # Schema Markup Data
    schema_data = models.JSONField(default=dict, blank=True)
    
    # Listing Stats (cached)
    listing_count = models.IntegerField(default=0)
    min_price = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    max_price = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    avg_price = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    published_at = models.DateTimeField(null=True, blank=True)
    
    # Audit
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_location_pages'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'location_pages'
        ordering = ['level', 'name']
        indexes = [
            models.Index(fields=['slug', 'level']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.level})"
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        if not self.canonical_url:
            self.canonical_url = self.generate_canonical_url()
        if not self.schema_data:
            self.schema_data = self.generate_schema_markup()
        super().save(*args, **kwargs)
    
    def generate_canonical_url(self) -> str:
        """Generate canonical URL based on hierarchy."""
        base_url = getattr(settings, 'SITE_URL', 'https://urbanhive.co.ke')
        
        if self.level == 'county':
            return f"{base_url}/locations/{self.slug}"
        elif self.level == 'subcounty' and self.parent:
            return f"{base_url}/locations/{self.parent.slug}/{self.slug}"
        else:
            # Build full path
            parts = [self.slug]
            current = self.parent
            while current:
                parts.insert(0, current.slug)
                current = current.parent
            return f"{base_url}/locations/{'/'.join(parts)}"
    
    def generate_schema_markup(self) -> Dict:
        """Generate JSON-LD schema markup for the location."""
        schema = {
            "@context": "https://schema.org",
            "@type": "Place",
            "name": self.name,
            "url": self.canonical_url,
            "description": self.meta_description or self.intro_content[:160] if self.intro_content else '',
        }
        
        if self.latitude and self.longitude:
            schema["geo"] = {
                "@type": "GeoCoordinates",
                "latitude": str(self.latitude),
                "longitude": str(self.longitude)
            }
        
        # Add address based on level
        if self.level == 'county':
            schema["address"] = {
                "@type": "PostalAddress",
                "addressRegion": self.name,
                "addressCountry": "KE"
            }
        elif self.level == 'subcounty' and self.parent:
            schema["address"] = {
                "@type": "PostalAddress",
                "addressLocality": self.name,
                "addressRegion": self.parent.name,
                "addressCountry": "KE"
            }
        
        return schema
    
    def get_listings_queryset(self):
        """Get listings in this location."""
        from modules.rems.real_estate.listings.models import Listing
        
        # This would filter listings by location
        # Implementation depends on how listings reference locations
        return Listing.objects.filter(
            status='published',
            visibility='public'
        )


class ListingSchemaMarkup:
    """
    Generates schema.org markup for real estate listings.
    """
    
    @classmethod
    def generate(cls, listing) -> Dict:
        """Generate JSON-LD schema for a listing."""
        plot = listing.plot
        location = plot.location if hasattr(plot, 'location') and plot.location else None
        
        schema = {
            "@context": "https://schema.org",
            "@type": "RealEstateListing",
            "name": f"{listing.category} Land in {location.name if location else 'Kenya'}",
            "description": f"Prime {listing.category} land for sale. {listing.tenure} tenure with {plot.size_sqm if hasattr(plot, 'size_sqm') else 'N/A'} sqm.",
            "url": listing.canonical_url,
            "datePosted": listing.published_at.isoformat() if listing.published_at else '',
            "offers": {
                "@type": "Offer",
                "price": str(listing.price),
                "priceCurrency": "KES",
                "availability": "https://schema.org/InStock"
            },
            "size": {
                "@type": "QuantitativeValue",
                "value": float(plot.size_sqm) if hasattr(plot, 'size_sqm') else 0,
                "unitCode": "MTK"
            }
        }
        
        # Add geo coordinates
        if location and hasattr(location, 'latitude') and location.latitude:
            schema["geo"] = {
                "@type": "GeoCoordinates",
                "latitude": str(location.latitude),
                "longitude": str(location.longitude)
            }
        
        # Add address
        if location:
            county_name = location.parent.name if hasattr(location, 'parent') and location.parent else location.name
            schema["address"] = {
                "@type": "PostalAddress",
                "addressLocality": location.name,
                "addressRegion": county_name,
                "addressCountry": "KE"
            }
        
        # Add images
        primary_image = listing.media_files.filter(is_primary=True).first()
        if primary_image and primary_image.file:
            schema["image"] = primary_image.file.url
        
        return schema


class SEOContentCalendar(models.Model):
    """
    Content calendar for SEO content production.
    Managed through REMS approval and publishing pipeline.
    """
    
    CONTENT_TYPE_CHOICES = [
        ('county_page', 'County Landing Page'),
        ('subcounty_page', 'Sub-County Landing Page'),
        ('blog_post', 'Blog Post'),
        ('area_guide', 'Area Guide'),
        ('market_report', 'Market Report'),
        ('listing_content', 'Listing Content Update'),
        ('project_page', 'Project Page'),
    ]
    
    STATUS_CHOICES = [
        ('planned', 'Planned'),
        ('brief_created', 'Brief Created'),
        ('in_progress', 'In Progress'),
        ('review', 'In Review'),
        ('approved', 'Approved'),
        ('published', 'Published'),
        ('cancelled', 'Cancelled'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Content Type
    content_type = models.CharField(max_length=30, choices=CONTENT_TYPE_CHOICES)
    
    # Target
    title = models.CharField(max_length=255)
    target_location = models.ForeignKey(LocationPage, on_delete=models.SET_NULL, null=True, blank=True)
    target_listing = models.ForeignKey(
        'listings.Listing',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    # SEO Targets
    primary_keyword = models.CharField(max_length=255)
    secondary_keywords = models.JSONField(default=list, blank=True)
    target_word_count = models.IntegerField(default=1500)
    
    # Content
    seo_brief = models.TextField(blank=True, help_text="AI-generated SEO brief")
    content_draft = models.TextField(blank=True)
    content_final = models.TextField(blank=True)
    
    # Schedule
    scheduled_date = models.DateField()
    
    # Workflow
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planned')
    
    # Assignment
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_content'
    )
    
    # Approval
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_content'
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_content'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Publication
    published_url = models.URLField(max_length=500, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    
    # Metrics (post-publication)
    page_views = models.IntegerField(default=0)
    organic_traffic = models.IntegerField(default=0)
    avg_time_on_page = models.FloatField(default=0)
    
    # Audit
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_seo_content'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'seo_content_calendar'
        ordering = ['scheduled_date', 'status']
    
    def __str__(self):
        return f"{self.title} ({self.scheduled_date})"


class LocationPageGenerator:
    """
    Generates location pages for all 47 Kenya counties.
    """
    
    def __init__(self):
        self.base_url = getattr(settings, 'SITE_URL', 'https://urbanhive.co.ke')
    
    @transaction.atomic
    def generate_all_counties(self, created_by=None):
        """Generate location pages for all counties and sub-counties."""
        created_pages = []
        
        for county_slug, county_data in KENYA_COUNTIES.items():
            # Create county page
            county_page, created = LocationPage.objects.get_or_create(
                slug=county_slug,
                level='county',
                defaults={
                    'name': county_data['name'],
                    'title': f"Land for Sale in {county_data['name']} County | UrbanHive",
                    'meta_description': f"Find prime land for sale in {county_data['name']} County, Kenya. Browse verified plots, check prices, and invest in your future with UrbanHive.",
                    'h1_heading': f"Land for Sale in {county_data['name']} County",
                    'intro_content': self._generate_county_intro(county_data['name']),
                    'latitude': county_data['coordinates']['lat'],
                    'longitude': county_data['coordinates']['lng'],
                    'status': 'draft',
                    'created_by': created_by
                }
            )
            
            if created:
                created_pages.append(county_page)
            
            # Create sub-county pages
            for subcounty_name in county_data['sub_counties']:
                subcounty_slug = slugify(subcounty_name)
                
                subcounty_page, created = LocationPage.objects.get_or_create(
                    slug=subcounty_slug,
                    level='subcounty',
                    parent=county_page,
                    defaults={
                        'name': subcounty_name,
                        'title': f"Land for Sale in {subcounty_name}, {county_data['name']} | UrbanHive",
                        'meta_description': f"Browse verified land for sale in {subcounty_name}, {county_data['name']} County. Find plots at the best prices.",
                        'h1_heading': f"Land for Sale in {subcounty_name}",
                        'intro_content': self._generate_subcounty_intro(subcounty_name, county_data['name']),
                        'status': 'draft',
                        'created_by': created_by
                    }
                )
                
                if created:
                    created_pages.append(subcounty_page)
        
        return created_pages
    
    def _generate_county_intro(self, county_name: str) -> str:
        """Generate intro content for a county page."""
        return f"""
{county_name} County offers diverse investment opportunities in land and real estate.
Whether you're looking for residential plots, commercial land, or agricultural investment,
{county_name} has options to suit every budget and development need.

Browse our verified listings below to find your perfect plot in {county_name} County.
All listings are thoroughly vetted with complete due diligence documentation.
""".strip()
    
    def _generate_subcounty_intro(self, subcounty_name: str, county_name: str) -> str:
        """Generate intro content for a sub-county page."""
        return f"""
Discover prime land for sale in {subcounty_name}, {county_name} County.
This growing area offers excellent value for investors and homeowners alike.

Our verified listings in {subcounty_name} include residential, commercial, and
mixed-use plots with clear titles and complete documentation.
""".strip()


# Celery Tasks
@shared_task
def update_location_page_stats():
    """Update listing stats for all location pages."""
    from modules.rems.real_estate.listings.models import Listing
    
    pages = LocationPage.objects.filter(status='published')
    
    for page in pages:
        # This would calculate actual stats based on location filtering
        # Simplified for now
        page.listing_count = 0  # Would count listings in this location
        page.save(update_fields=['listing_count', 'min_price', 'max_price', 'avg_price', 'updated_at'])


@shared_task
def generate_county_pages():
    """Generate location pages for all counties."""
    generator = LocationPageGenerator()
    created = generator.generate_all_counties()
    return {'created': len(created)}









