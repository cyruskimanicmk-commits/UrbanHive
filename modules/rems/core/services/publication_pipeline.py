"""
Listing Publication Pipeline Service.

When a listing is published in REMS, this service automatically:
1. Generates the canonical URL
2. Publishes to website search index
3. Generates landing page variants with tracking templates
4. Creates SocialJob and AdJob for social/ad campaigns
5. Emits domain events to CRM and analytics
"""
import uuid
import hashlib
from typing import Optional, Dict, List, Any
from datetime import datetime, timedelta
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from celery import shared_task


class CanonicalURLGenerator:
    """
    Generates SEO-friendly canonical URLs for listings.
    Ensures uniqueness in URL registry.
    """
    
    BASE_URL = getattr(settings, 'SITE_URL', 'https://urbanhive.co.ke')
    
    def generate_listing_url(self, listing) -> str:
        """
        Generate canonical URL for a listing.
        Format: /listings/{county-slug}/{project-slug}/{plot-slug}
        """
        plot = listing.plot
        project = plot.project if hasattr(plot, 'project') else None
        location = plot.location if hasattr(plot, 'location') else None
        
        # Build slug components
        county_slug = self._get_county_slug(location)
        project_slug = slugify(project.name) if project else 'standalone'
        plot_slug = slugify(f"plot-{plot.plot_number or plot.id}")
        
        # Construct path
        path = f"/listings/{county_slug}/{project_slug}/{plot_slug}"
        
        # Ensure uniqueness
        path = self._ensure_unique_path(path, listing.id)
        
        return f"{self.BASE_URL}{path}"
    
    def _get_county_slug(self, location) -> str:
        """Get county slug from location hierarchy."""
        if not location:
            return 'kenya'
        
        # Traverse up to county level
        current = location
        while current and current.level > 1:  # 1 = County level
            current = current.parent
        
        return slugify(current.name) if current else 'kenya'
    
    def _ensure_unique_path(self, path: str, listing_id: uuid.UUID) -> str:
        """Ensure URL path is unique, add suffix if needed."""
        from modules.rems.real_estate.listings.models import Listing
        
        existing = Listing.objects.filter(canonical_url__endswith=path).exclude(id=listing_id).first()
        if not existing:
            return path
        
        # Add unique suffix
        suffix = str(listing_id)[:8]
        return f"{path}-{suffix}"
    
    def generate_location_url(self, location) -> str:
        """Generate URL for a location page."""
        if location.level == 1:  # County
            return f"{self.BASE_URL}/locations/{slugify(location.name)}"
        elif location.level == 2:  # Sub-county
            county = location.parent
            return f"{self.BASE_URL}/locations/{slugify(county.name)}/{slugify(location.name)}"
        else:
            # Build full path
            parts = []
            current = location
            while current:
                parts.insert(0, slugify(current.name))
                current = current.parent
            return f"{self.BASE_URL}/locations/{'/'.join(parts[1:])}"  # Skip country


class TrackingTemplateGenerator:
    """
    Generates tracking templates with UTM parameters and platform click IDs.
    """
    
    PLATFORM_TEMPLATES = {
        'meta': {
            'url_suffix': '?utm_source=facebook&utm_medium=cpc&utm_campaign={{campaign.name}}&utm_content={{ad.name}}&fbclid={{fbclid}}',
            'click_id_param': 'fbclid',
            'click_id_template': '{{fbclid}}'
        },
        'meta_instagram': {
            'url_suffix': '?utm_source=instagram&utm_medium=cpc&utm_campaign={{campaign.name}}&utm_content={{ad.name}}&fbclid={{fbclid}}',
            'click_id_param': 'fbclid',
            'click_id_template': '{{fbclid}}'
        },
        'google': {
            'url_suffix': '?utm_source=google&utm_medium=cpc&utm_campaign={campaignid}&utm_content={creative}&gclid={gclid}',
            'click_id_param': 'gclid',
            'click_id_template': '{gclid}'
        },
        'google_display': {
            'url_suffix': '?utm_source=google&utm_medium=display&utm_campaign={campaignid}&gclid={gclid}',
            'click_id_param': 'gclid',
            'click_id_template': '{gclid}'
        },
        'tiktok': {
            'url_suffix': '?utm_source=tiktok&utm_medium=cpc&utm_campaign={{campaign.name}}&ttclid={{ttclid}}',
            'click_id_param': 'ttclid',
            'click_id_template': '{{ttclid}}'
        },
        'linkedin': {
            'url_suffix': '?utm_source=linkedin&utm_medium=cpc&utm_campaign={{campaign.name}}',
            'click_id_param': None,
            'click_id_template': None
        },
        'email': {
            'url_suffix': '?utm_source=email&utm_medium=email&utm_campaign={{campaign_name}}',
            'click_id_param': None,
            'click_id_template': None
        },
        'sms': {
            'url_suffix': '?utm_source=sms&utm_medium=sms&utm_campaign={{campaign_name}}',
            'click_id_param': None,
            'click_id_template': None
        }
    }
    
    def generate_tracking_template(
        self,
        platform: str,
        campaign_name: str,
        ad_set_name: str = '',
        ad_name: str = '',
        content_id: str = ''
    ) -> Dict[str, Any]:
        """
        Generate complete tracking template for a platform.
        """
        template_config = self.PLATFORM_TEMPLATES.get(platform, self.PLATFORM_TEMPLATES['meta'])
        
        return {
            'platform': platform,
            'url_suffix': template_config['url_suffix'],
            'click_id_param': template_config['click_id_param'],
            'click_id_template': template_config['click_id_template'],
            'utm_params': {
                'utm_source': platform.split('_')[0],
                'utm_medium': 'cpc',
                'utm_campaign': campaign_name,
                'utm_content': ad_name or content_id,
                'utm_term': ad_set_name
            }
        }


class LandingPageVariantGenerator:
    """
    Generates landing page variants for campaigns with full tracking.
    """
    
    def __init__(self):
        self.url_generator = CanonicalURLGenerator()
        self.tracking_generator = TrackingTemplateGenerator()
    
    def create_variant(
        self,
        listing,
        platform: str,
        campaign_name: str,
        utm_source: str = None,
        utm_medium: str = 'cpc',
        utm_campaign: str = None,
        utm_content: str = '',
        utm_term: str = ''
    ):
        """
        Create a landing page variant for a campaign.
        """
        from modules.rems.real_estate.listings.models import LandingPageVariant
        
        canonical_url = listing.canonical_url
        
        # Build variant URL with tracking
        variant_path = f"/l/{listing.public_id}"
        query_params = []
        
        if utm_source:
            query_params.append(f"utm_source={utm_source}")
        if utm_medium:
            query_params.append(f"utm_medium={utm_medium}")
        if utm_campaign or campaign_name:
            query_params.append(f"utm_campaign={slugify(utm_campaign or campaign_name)}")
        if utm_content:
            query_params.append(f"utm_content={slugify(utm_content)}")
        if utm_term:
            query_params.append(f"utm_term={slugify(utm_term)}")
        
        variant_url = f"{self.url_generator.BASE_URL}{variant_path}"
        if query_params:
            variant_url += "?" + "&".join(query_params)
        
        # Generate tracking template
        tracking_template = self.tracking_generator.generate_tracking_template(
            platform=platform,
            campaign_name=campaign_name
        )
        
        # Create variant record
        variant = LandingPageVariant.objects.create(
            listing=listing,
            canonical_url=canonical_url,
            variant_url=variant_url,
            utm_source=utm_source or platform.split('_')[0],
            utm_medium=utm_medium,
            utm_campaign=utm_campaign or campaign_name,
            utm_content=utm_content,
            utm_term=utm_term,
            gclid_template='{gclid}' if 'google' in platform else '',
            fbclid_template='{fbclid}' if platform in ['meta', 'meta_instagram'] else '',
            tracking_template=tracking_template
        )
        
        return variant


class SocialJobCreator:
    """
    Creates SocialJob records for organic social posts.
    Links to listing via business_anchor_id with locked destination URL.
    """
    
    def create_for_listing(
        self,
        listing,
        channels: List[str] = None,
        created_by=None
    ) -> List:
        """
        Create draft social jobs for a published listing.
        """
        from integration_layer.service.social_publishing.models.social_job import SocialJob
        
        channels = channels or ['facebook', 'instagram']
        jobs = []
        
        for channel in channels:
            # Generate idempotency key
            idempotency_key = f"listing-{listing.id}-{channel}-{timezone.now().strftime('%Y%m%d')}"
            
            # Check if job already exists
            existing = SocialJob.objects.filter(idempotency_key=idempotency_key).first()
            if existing:
                jobs.append(existing)
                continue
            
            # Create job
            job = SocialJob.objects.create(
                idempotency_key=idempotency_key,
                channel=channel,
                target_account=self._get_account_for_channel(channel),
                post_type='image' if channel in ['instagram', 'facebook'] else 'text',
                content=self._generate_post_content(listing, channel),
                hashtags=self._generate_hashtags(listing),
                media_attachments=self._get_media_attachments(listing),
                links=[{
                    'url': listing.canonical_url,
                    'display_text': 'View Listing'
                }],
                business_anchor_type='listing',
                business_anchor_id=listing.id,
                crm_correlation_id=str(listing.id),
                state='draft',
                created_by=created_by
            )
            jobs.append(job)
        
        return jobs
    
    def _get_account_for_channel(self, channel: str) -> str:
        """Get the target account for a channel."""
        accounts = getattr(settings, 'SOCIAL_ACCOUNTS', {})
        return accounts.get(channel, '')
    
    def _generate_post_content(self, listing, channel: str) -> str:
        """Generate post content for listing."""
        plot = listing.plot
        location_name = plot.location.name if hasattr(plot, 'location') and plot.location else 'Kenya'
        
        templates = {
            'facebook': f"""🏡 New Listing Alert!

Prime {listing.category} land available in {location_name}!

✅ Size: {plot.size_sqm} sqm
✅ Tenure: {listing.tenure}
✅ Price: KES {listing.price:,.0f}

Ready for immediate development. Secure your investment today!

📍 Visit the link below for more details.""",
            
            'instagram': f"""🏡 Prime Land Available in {location_name}!

📐 {plot.size_sqm} sqm | 💰 KES {listing.price:,.0f}

{listing.tenure} | Ready for development

Link in bio for details 👆""",
            
            'x': f"""🏡 New Listing: {listing.category} land in {location_name}

📐 {plot.size_sqm} sqm
💰 KES {listing.price:,.0f}

View details 👇
{listing.canonical_url}"""
        }
        
        return templates.get(channel, templates['facebook'])
    
    def _generate_hashtags(self, listing) -> str:
        """Generate relevant hashtags."""
        plot = listing.plot
        location_name = plot.location.name if hasattr(plot, 'location') and plot.location else ''
        
        base_tags = ['#LandForSale', '#Kenya', '#RealEstate', '#Investment', '#Property']
        location_tags = [f"#{location_name.replace(' ', '')}", '#NairobiRealEstate'] if location_name else []
        
        return ','.join(base_tags + location_tags)
    
    def _get_media_attachments(self, listing) -> List[Dict]:
        """Get media attachments from listing."""
        attachments = []
        
        for media in listing.media_files.filter(media_type='image')[:4]:
            attachments.append({
                'type': 'image',
                'url': media.file.url if media.file else '',
                'caption': media.caption or ''
            })
        
        return attachments


class AdJobCreator:
    """
    Creates AdJob records that mirror Meta Business Suite objects.
    Destination URL locked to listing or landing page.
    """
    
    def create_campaign_for_listing(
        self,
        listing,
        platform: str = 'meta',
        objective: str = 'lead_gen',
        daily_budget: Decimal = Decimal('1000'),
        targeting: Dict = None,
        created_by=None
    ) -> Dict:
        """
        Create Campaign → Ad Set → Ad hierarchy for a listing.
        """
        from integration_layer.service.social_publishing.models.ad_job import (
            AdJob, AdJobType, AdJobState, CampaignObjective, Platform
        )
        
        # Create landing page variant first
        variant_generator = LandingPageVariantGenerator()
        campaign_name = f"{listing.plot.location.name if hasattr(listing.plot, 'location') and listing.plot.location else 'Kenya'} - {listing.category} - {timezone.now().strftime('%Y%m')}"
        
        variant = variant_generator.create_variant(
            listing=listing,
            platform=platform,
            campaign_name=campaign_name
        )
        
        # Create Campaign
        campaign = AdJob.objects.create(
            idempotency_key=f"campaign-{listing.id}-{platform}-{timezone.now().strftime('%Y%m%d')}",
            platform=Platform.META if platform == 'meta' else Platform.GOOGLE,
            job_type=AdJobType.CAMPAIGN,
            account_id=self._get_ad_account(platform),
            name=campaign_name,
            objective=objective,
            daily_budget=daily_budget,
            currency='KES',
            listing_id=listing.id,
            location_id=listing.plot.location.id if hasattr(listing.plot, 'location') and listing.plot.location else None,
            landing_page_variant_id=variant.id,
            state=AdJobState.DRAFT,
            created_by=created_by
        )
        
        # Create Ad Set
        adset_targeting = targeting or self._default_targeting(listing)
        adset = AdJob.objects.create(
            idempotency_key=f"adset-{listing.id}-{platform}-{timezone.now().strftime('%Y%m%d')}",
            platform=Platform.META if platform == 'meta' else Platform.GOOGLE,
            job_type=AdJobType.AD_SET,
            parent_campaign=campaign,
            account_id=self._get_ad_account(platform),
            name=f"{campaign_name} - Ad Set",
            targeting=adset_targeting,
            listing_id=listing.id,
            location_id=listing.plot.location.id if hasattr(listing.plot, 'location') and listing.plot.location else None,
            landing_page_variant_id=variant.id,
            state=AdJobState.DRAFT,
            created_by=created_by
        )
        
        # Create Ad
        creative = self._generate_creative(listing, variant)
        ad = AdJob.objects.create(
            idempotency_key=f"ad-{listing.id}-{platform}-{timezone.now().strftime('%Y%m%d')}",
            platform=Platform.META if platform == 'meta' else Platform.GOOGLE,
            job_type=AdJobType.AD,
            parent_ad_set=adset,
            account_id=self._get_ad_account(platform),
            name=f"{campaign_name} - Ad",
            creative=creative,
            listing_id=listing.id,
            location_id=listing.plot.location.id if hasattr(listing.plot, 'location') and listing.plot.location else None,
            landing_page_variant_id=variant.id,
            state=AdJobState.DRAFT,
            created_by=created_by
        )
        
        return {
            'campaign': campaign,
            'adset': adset,
            'ad': ad,
            'landing_page_variant': variant
        }
    
    def _get_ad_account(self, platform: str) -> str:
        """Get ad account ID for platform."""
        accounts = getattr(settings, 'AD_ACCOUNTS', {})
        return accounts.get(platform, '')
    
    def _default_targeting(self, listing) -> Dict:
        """Generate default targeting based on listing."""
        location = listing.plot.location if hasattr(listing.plot, 'location') else None
        
        return {
            'geo_targeting': {
                'countries': ['KE'],
                'regions': [location.name] if location else []
            },
            'age_min': 25,
            'age_max': 65,
            'interests': ['Real estate', 'Property investment', 'Land', 'Home ownership'],
            'behaviors': ['Engaged shoppers']
        }
    
    def _generate_creative(self, listing, variant) -> Dict:
        """Generate ad creative content."""
        plot = listing.plot
        location_name = plot.location.name if hasattr(plot, 'location') and plot.location else 'Kenya'
        
        # Get primary image
        primary_image = listing.media_files.filter(is_primary=True).first()
        if not primary_image:
            primary_image = listing.media_files.filter(media_type='image').first()
        
        return {
            'destination_type': 'landing_page',
            'destination_url': variant.variant_url,
            'headline': f"Prime Land in {location_name}",
            'primary_text': f"Own a {plot.size_sqm} sqm plot for KES {listing.price:,.0f}. Ready for development with {listing.tenure} tenure.",
            'description': f"{listing.category} land available. Secure your investment today!",
            'call_to_action': 'LEARN_MORE',
            'image_url': primary_image.file.url if primary_image and primary_image.file else '',
            'link_caption': 'urbanhive.co.ke'
        }


class PublicationPipeline:
    """
    Main publication pipeline service.
    Orchestrates the complete listing publication flow.
    """
    
    def __init__(self):
        self.url_generator = CanonicalURLGenerator()
        self.variant_generator = LandingPageVariantGenerator()
        self.social_creator = SocialJobCreator()
        self.ad_creator = AdJobCreator()
    
    @transaction.atomic
    def publish_listing(
        self,
        listing,
        published_by,
        create_social_jobs: bool = True,
        create_ad_jobs: bool = False,
        ad_platforms: List[str] = None,
        ad_budget: Decimal = None
    ) -> Dict[str, Any]:
        """
        Execute complete publication pipeline for a listing.
        
        Steps:
        1. Validate publication checklist
        2. Generate canonical URL
        3. Publish to search index
        4. Generate landing page variant
        5. Create SocialJob (optional)
        6. Create AdJob (optional)
        7. Emit domain events
        """
        result = {
            'success': False,
            'listing_id': str(listing.id),
            'canonical_url': None,
            'landing_variants': [],
            'social_jobs': [],
            'ad_jobs': [],
            'errors': []
        }
        
        try:
            # Step 1: Validate publication checklist
            validation = self._validate_publication_checklist(listing)
            if not validation['passed']:
                result['errors'] = validation['failed_checks']
                return result
            
            # Step 2: Generate canonical URL
            canonical_url = self.url_generator.generate_listing_url(listing)
            listing.canonical_url = canonical_url
            listing.published_at = timezone.now()
            listing.status = 'published'
            listing.visibility = 'public'
            listing.save(update_fields=['canonical_url', 'published_at', 'status', 'visibility', 'updated_at'])
            
            result['canonical_url'] = canonical_url
            
            # Step 3: Publish to search index
            self._publish_to_search_index(listing)
            
            # Step 4: Generate default landing page variant
            default_variant = self.variant_generator.create_variant(
                listing=listing,
                platform='organic',
                campaign_name='organic',
                utm_source='website',
                utm_medium='organic'
            )
            result['landing_variants'].append({
                'id': str(default_variant.id),
                'url': default_variant.variant_url
            })
            
            # Step 5: Create SocialJob (optional)
            if create_social_jobs:
                social_jobs = self.social_creator.create_for_listing(
                    listing=listing,
                    channels=['facebook', 'instagram'],
                    created_by=published_by
                )
                result['social_jobs'] = [str(job.id) for job in social_jobs]
            
            # Step 6: Create AdJob (optional)
            if create_ad_jobs:
                ad_platforms = ad_platforms or ['meta']
                for platform in ad_platforms:
                    ad_result = self.ad_creator.create_campaign_for_listing(
                        listing=listing,
                        platform=platform,
                        daily_budget=ad_budget or Decimal('1000'),
                        created_by=published_by
                    )
                    result['ad_jobs'].append({
                        'platform': platform,
                        'campaign_id': str(ad_result['campaign'].id),
                        'adset_id': str(ad_result['adset'].id),
                        'ad_id': str(ad_result['ad'].id)
                    })
                    result['landing_variants'].append({
                        'id': str(ad_result['landing_page_variant'].id),
                        'url': ad_result['landing_page_variant'].variant_url,
                        'platform': platform
                    })
            
            # Step 7: Emit domain events
            self._emit_publication_events(listing, published_by)
            
            result['success'] = True
            
        except Exception as e:
            result['errors'].append(str(e))
            raise
        
        return result
    
    def _validate_publication_checklist(self, listing) -> Dict:
        """Validate publication checklist gates."""
        checks = {
            'due_diligence_complete': listing.due_diligence_flags.get('complete', False),
            'ownership_verified': listing.readiness_evidence.get('ownership_verified', False),
            'pricing_approved': listing.pricing_version > 0,
            'media_approved': listing.media_files.filter(is_primary=True).exists(),
            'readiness_gate_passed': listing.readiness_checked_at is not None
        }
        
        failed = [k for k, v in checks.items() if not v]
        
        return {
            'passed': len(failed) == 0,
            'checks': checks,
            'failed_checks': failed
        }
    
    def _publish_to_search_index(self, listing):
        """Publish listing to search index (Elasticsearch/Typesense)."""
        # Queue async task for search indexing
        index_listing_task.delay(str(listing.id))
    
    def _emit_publication_events(self, listing, published_by):
        """Emit domain events for CRM and analytics."""
        emit_listing_published_event.delay(
            listing_id=str(listing.id),
            canonical_url=listing.canonical_url,
            published_by_id=str(published_by.id),
            published_at=listing.published_at.isoformat()
        )


# Celery Tasks
@shared_task
def index_listing_task(listing_id: str):
    """Index listing in search engine."""
    from modules.rems.real_estate.listings.models import Listing
    
    try:
        listing = Listing.objects.get(id=listing_id)
        
        # Build search document
        doc = {
            'id': str(listing.id),
            'public_id': str(listing.public_id),
            'title': f"{listing.category} - {listing.plot.location.name if hasattr(listing.plot, 'location') and listing.plot.location else 'Kenya'}",
            'category': listing.category,
            'tenure': listing.tenure,
            'price': float(listing.price),
            'size_sqm': float(listing.plot.size_sqm) if hasattr(listing.plot, 'size_sqm') else 0,
            'location_name': listing.plot.location.name if hasattr(listing.plot, 'location') and listing.plot.location else '',
            'county': '',  # To be populated from location hierarchy
            'canonical_url': listing.canonical_url,
            'visibility': listing.visibility,
            'status': listing.status,
            'published_at': listing.published_at.isoformat() if listing.published_at else None,
        }
        
        # Index to search engine (placeholder for actual implementation)
        # search_client.index('listings', doc)
        
        # Update search index version
        listing.search_index_version += 1
        listing.save(update_fields=['search_index_version', 'updated_at'])
        
    except Listing.DoesNotExist:
        pass


@shared_task
def emit_listing_published_event(
    listing_id: str,
    canonical_url: str,
    published_by_id: str,
    published_at: str
):
    """Emit ListingPublished domain event."""
    from integration_layer.service.core.models.events import EventGatewayEvent
    
    # Create event record
    EventGatewayEvent.objects.create(
        name='ListingPublished',
        source='rems',
        listing_id=listing_id,
        payload={
            'listing_id': listing_id,
            'canonical_url': canonical_url,
            'published_by': published_by_id,
            'published_at': published_at,
            'department_owner': 'land_inventory',
            'supporting_departments': ['marketing', 'sales']
        },
        dedup_key=f"ListingPublished-{listing_id}-{published_at}",
        status='accepted'
    )
    
    # TODO: Fan out to CRM, analytics, etc.









