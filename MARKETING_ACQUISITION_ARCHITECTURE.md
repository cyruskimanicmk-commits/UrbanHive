# UrbanHive Marketing Acquisition Architecture

**Version:** 2.0  
**Date:** December 2024  
**Status:** Production Architecture Specification

---

## Executive Summary

This document defines the end-to-end marketing acquisition architecture that positions the **website and landing pages as the fastest acquisition surfaces**, while establishing **REMS as the single operational console** for creating, approving, publishing, and optimizing listings and ads. Every write action flows through the **Integration Layer**, which syncs to CRM and returns analytics back into REMS.

---

## 1. Core Architectural Principles

### 1.1 REMS as the Single Source of Truth

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                               REMS (Operational Console)                        │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────┐│
│  │ Listing Manager │  │  Ad Manager     │  │ Lead Inbox      │  │ Analytics   ││
│  │ - Create/Edit   │  │ - Campaigns     │  │ - Owner Assign  │  │ - Dashboards││
│  │ - Approve       │  │ - Ad Sets       │  │ - Site Visits   │  │ - Reports   ││
│  │ - Publish       │  │ - Ads           │  │ - Pipeline      │  │ - Exports   ││
│  │ - Optimize      │  │ - Approvals     │  │ - Follow-ups    │  │ - Insights  ││
│  └─────────────────┘  └─────────────────┘  └─────────────────┘  └─────────────┘│
└─────────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ All Write Actions
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           INTEGRATION LAYER                                      │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────┐│
│  │ Event Gateway   │  │ CRM Sync        │  │ Ad Platform     │  │ Analytics   ││
│  │ (Server-Side)   │  │ (HubSpot/Zoho)  │  │ Connectors      │  │ Ingestor    ││
│  └─────────────────┘  └─────────────────┘  └─────────────────┘  └─────────────┘│
└─────────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        EXTERNAL PLATFORMS                                        │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────┐│
│  │ Website         │  │ Meta Business   │  │ Google Ads      │  │ CRM         ││
│  │ Landing Pages   │  │ Suite           │  │ Analytics       │  │ HubSpot/Zoho││
│  └─────────────────┘  └─────────────────┘  └─────────────────┘  └─────────────┘│
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 1.2 RBAC Governance Matrix

| Action | Admin 1 | Admin 2 | Marketing Manager | Marketing Staff | Sales |
|--------|---------|---------|-------------------|-----------------|-------|
| Connect/Rotate OAuth Tokens | ✅ | ✅ | ❌ | ❌ | ❌ |
| Create Listing Draft | ✅ | ✅ | ✅ | ✅ | ❌ |
| Approve Listing | ✅ | ✅ | ✅ | ❌ | ❌ |
| Publish Listing | ✅ | ✅ | ❌ | ❌ | ❌ |
| Create Ad Campaign | ✅ | ✅ | ✅ | ✅ | ❌ |
| Approve Ad Campaign | ✅ | ✅ | ✅ | ❌ | ❌ |
| Modify Ad Spend | ✅ | ✅ | ❌ | ❌ | ❌ |
| Publish Ad | ✅ | ✅ | ❌ | ❌ | ❌ |
| Change Tracking Config | ✅ | ✅ | ❌ | ❌ | ❌ |
| Export Reports | ✅ | ✅ | ✅ | ✅ | ✅ |
| View Analytics | ✅ | ✅ | ✅ | ✅ | ✅ |

---

## 2. Listing Structure & URL Architecture

### 2.1 One Plot → One ListingId → One Canonical URL

```
Plot (Physical Asset)
    │
    └── Listing (Business Representation)
            │
            ├── ListingId: UUID (e.g., 550e8400-e29b-41d4-a716-446655440000)
            │
            ├── Canonical URL: https://urbanhive.co.ke/listings/{slug}
            │                  (e.g., https://urbanhive.co.ke/listings/machakos-matatuu-plot-a15)
            │
            └── Landing Page Variants (Campaign-Specific)
                    │
                    ├── Variant 1: /l/{listing-id}?utm_source=facebook&utm_campaign=xmas24&fbclid={fbclid}
                    ├── Variant 2: /l/{listing-id}?utm_source=google&utm_campaign=brand&gclid={gclid}
                    └── Variant 3: /l/{listing-id}?utm_source=instagram&utm_campaign=reels_q4&fbclid={fbclid}
```

### 2.2 Canonical URL Structure

```python
# URL Pattern Hierarchy
CANONICAL_URL_PATTERNS = {
    "listing": "/listings/{county-slug}/{project-slug}/{plot-slug}",
    "project": "/projects/{county-slug}/{project-slug}",
    "county": "/locations/{county-slug}",
    "subcounty": "/locations/{county-slug}/{subcounty-slug}",
}

# Examples:
# /listings/machakos/matatuu-gardens/plot-a15
# /projects/kiambu/juja-farm-phase-2
# /locations/nairobi
# /locations/nairobi/westlands
```

### 2.3 Landing Page Variant Generation

When a listing is published, the system automatically generates landing page variants:

```python
class LandingPageVariant:
    """
    Generated for each campaign targeting a listing.
    Contains UTM parameters and platform click ID templates.
    """
    
    # Core fields
    listing_id: UUID
    canonical_url: str  # e.g., https://urbanhive.co.ke/listings/machakos-matatuu-plot-a15
    variant_url: str    # e.g., https://urbanhive.co.ke/l/550e8400?campaign=xmas24
    
    # UTM Parameters (stored for tracking)
    utm_source: str      # facebook, google, instagram, email, sms
    utm_medium: str      # cpc, cpm, organic, referral
    utm_campaign: str    # xmas_2024, q4_push, brand_awareness
    utm_content: str     # carousel_1, video_testimonial, image_hero
    utm_term: str        # land_for_sale_nairobi, investment_plot_kenya
    
    # Platform Click ID Templates
    gclid_template: str  # {gclid} - Google Click ID
    fbclid_template: str # {fbclid} - Facebook Click ID
    dclid_template: str  # {dclid} - DoubleClick Click ID
    ttclid_template: str # {ttclid} - TikTok Click ID
    
    # Tracking Template (for ad platforms)
    tracking_template: dict  # Full tracking template configuration
```

---

## 3. Publication Pipeline

### 3.1 Listing Publication Flow

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│ REMS: Listing Published                                                          │
└────────────────────────────────────────────────────┬────────────────────────────┘
                                                     │
                                                     ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ Integration Layer: Publication Pipeline                                          │
│                                                                                  │
│  Step 1: Generate Canonical URL                                                  │
│  ────────────────────────────────                                                │
│  - Create SEO-friendly slug from location + project + plot                       │
│  - Ensure uniqueness in URL registry                                             │
│  - Update listing.canonical_url                                                  │
│                                                                                  │
│  Step 2: Publish to Website Search Index                                         │
│  ────────────────────────────────────────                                        │
│  - Index listing in Elasticsearch/Typesense                                      │
│  - Include: location, price, size, features, coordinates                         │
│  - Set visibility = "public"                                                     │
│                                                                                  │
│  Step 3: Generate Landing Page Variant                                           │
│  ───────────────────────────────────────                                         │
│  - Create LandingPageVariant record                                              │
│  - Attach tracking template with UTM structure                                   │
│  - Store fbclid/gclid templates                                                  │
│                                                                                  │
│  Step 4: Create SocialJob (for organic posts)                                    │
│  ────────────────────────────────────────────                                    │
│  - Auto-generate draft social posts                                              │
│  - Link to listing via business_anchor_id                                        │
│  - Lock destination URL to canonical URL                                         │
│  - Submit for brand/compliance review                                            │
│                                                                                  │
│  Step 5: Create AdJob (for paid campaigns)                                       │
│  ─────────────────────────────────────────                                       │
│  - Create Campaign, Ad Set, Ad hierarchy                                         │
│  - Link to listing via listing_id                                                │
│  - Lock destination URL to landing page variant                                  │
│  - Submit for content/budget/compliance review                                   │
│                                                                                  │
│  Step 6: Emit Domain Events                                                      │
│  ──────────────────────────────                                                  │
│  - ListingPublished event to CRM                                                 │
│  - ListingPublished event to analytics                                           │
│  - ListingPublished event to search indexer                                      │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 3.2 Publication Checklist Gates

```python
PUBLICATION_CHECKLIST = {
    "due_diligence_complete": {
        "required": True,
        "description": "Internal due diligence verified",
        "department": "Legal & Compliance"
    },
    "ownership_verified": {
        "required": True,
        "description": "Ownership evidence verified",
        "department": "Legal & Compliance"
    },
    "pricing_approved": {
        "required": True,
        "description": "Pricing approved by Finance",
        "department": "Finance & Accounting"
    },
    "media_approved": {
        "required": True,
        "description": "All media reviewed for brand compliance",
        "department": "Marketing & Customer Acquisition"
    },
    "readiness_gate_passed": {
        "required": True,
        "description": "Plot readiness gate (beacons, access, utilities)",
        "department": "Survey, Planning & Project Delivery"
    }
}
```

---

## 4. Ad Platform Integration (Meta Business Suite Alignment)

### 4.1 AdJob → Meta Object Mapping

```
REMS AdJob                    Meta Business Suite
──────────────────────────    ──────────────────────────
AdJob (type=campaign)    →    Campaign
    │
    └── AdJob (type=adset)  → Ad Set
            │
            └── AdJob (type=ad) → Ad
                    │
                    └── Creative → Ad Creative
```

### 4.2 Meta Business Suite Workflow Concepts in REMS

| Meta Concept | REMS Implementation |
|--------------|---------------------|
| Asset Library | MediaLibrary model with brand-approved assets |
| Creative Templates | AdCreativeTemplate with locked elements |
| Audience Targeting | AudienceSegment with demographic/interest rules |
| Placements | PlacementConfig (Feed, Stories, Reels, etc.) |
| Budgets | AdJob.daily_budget, AdJob.lifetime_budget |
| Schedules | AdJob.scheduled_start, AdJob.scheduled_end |
| Approvals | AdJobReview with multi-stage workflow |
| Insights | AdPerformanceMetric synced from Meta API |

### 4.3 Destination URL Governance

```python
class DestinationURLPolicy:
    """
    Enforces that all ads use approved link strategies.
    """
    
    ALLOWED_DESTINATIONS = [
        "listing_page",      # Canonical listing URL
        "landing_page",      # Campaign landing page variant
        "project_page",      # Project overview page
        "location_page",     # County/subcounty page
    ]
    
    def validate_destination(self, ad_job: AdJob) -> bool:
        """
        Validates that the ad destination URL is locked to an approved target.
        """
        destination_type = ad_job.creative.get("destination_type")
        destination_url = ad_job.creative.get("destination_url")
        
        if destination_type not in self.ALLOWED_DESTINATIONS:
            raise ValidationError(f"Destination type '{destination_type}' not allowed")
        
        if destination_type == "listing_page":
            # Must be the canonical URL
            listing = Listing.objects.get(id=ad_job.listing_id)
            if destination_url != listing.canonical_url:
                raise ValidationError("Listing ads must use canonical listing URL")
        
        elif destination_type == "landing_page":
            # Must be a registered landing page variant
            variant = LandingPageVariant.objects.filter(
                listing_id=ad_job.listing_id,
                variant_url=destination_url
            ).first()
            if not variant:
                raise ValidationError("Landing page URL not registered")
        
        return True
```

### 4.4 Call-to-Action Strategy

```python
CTA_STRATEGIES = {
    "lead_generation": {
        "primary_cta": "Schedule a Visit",
        "secondary_cta": "Request Payment Plan",
        "destination": "landing_page",  # Funnel with lead capture
        "tracking_events": ["ListingView", "LeadSubmit", "VisitBook"]
    },
    "awareness": {
        "primary_cta": "Learn More",
        "secondary_cta": "View Listing",
        "destination": "listing_page",  # Direct to listing
        "tracking_events": ["ListingView", "PageScroll"]
    },
    "conversion": {
        "primary_cta": "Reserve Now",
        "secondary_cta": "Make a Deposit",
        "destination": "landing_page",  # Conversion funnel
        "tracking_events": ["ListingView", "ReservationRequest", "DepositCleared"]
    }
}
```

---

## 5. Measurement Model & Attribution

### 5.1 Ad Measurement Identifiers

Every ad created from REMS stores the complete Meta/Google identifier chain:

```python
class AdMeasurementRecord(models.Model):
    """
    Links every click and lead to the exact ad and listing.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    
    # Ad Platform Identifiers
    campaign_id = models.CharField(max_length=100, db_index=True)
    adset_id = models.CharField(max_length=100, db_index=True)
    ad_id = models.CharField(max_length=100, db_index=True)
    creative_id = models.CharField(max_length=100, db_index=True)
    placement = models.CharField(max_length=50)  # feed, story, reel, etc.
    
    # Platform identifiers
    platform = models.CharField(max_length=20)  # meta, google
    account_id = models.CharField(max_length=100)
    
    # Business Context
    listing_id = models.ForeignKey('listings.Listing', on_delete=models.SET_NULL, null=True)
    location_id = models.ForeignKey('locations.Location', on_delete=models.SET_NULL, null=True)
    landing_page_variant_id = models.ForeignKey('listings.LandingPageVariant', on_delete=models.SET_NULL, null=True)
    
    # Click/Session Tracking
    click_id = models.CharField(max_length=255)  # fbclid or gclid
    session_id = models.CharField(max_length=255)
    
    # Attribution
    attribution_window = models.CharField(max_length=20)  # 1d_click, 7d_click, 1d_view
    
    # Outcome Tracking
    lead_id = models.ForeignKey('leads.Lead', on_delete=models.SET_NULL, null=True)
    conversion_value = models.DecimalField(max_digits=12, decimal_places=2, null=True)
    conversion_type = models.CharField(max_length=50)  # LeadSubmit, VisitBook, DepositCleared
    
    created_at = models.DateTimeField(auto_now_add=True)
```

### 5.2 Tracking Template Structure

```python
TRACKING_TEMPLATE = {
    "meta": {
        "url_template": "{lpurl}?utm_source=facebook&utm_medium=cpc&utm_campaign={campaign_name}&utm_content={ad_name}&fbclid={fbclid}",
        "parameters": {
            "campaign_id": "{{campaign.id}}",
            "adset_id": "{{adset.id}}",
            "ad_id": "{{ad.id}}",
            "creative_id": "{{ad.creative.id}}",
            "placement": "{{placement}}",
            "fbclid": "{{fbclid}}"
        }
    },
    "google": {
        "url_template": "{lpurl}?utm_source=google&utm_medium=cpc&utm_campaign={campaignid}&utm_content={creative}&gclid={gclid}",
        "parameters": {
            "campaign_id": "{campaignid}",
            "adgroup_id": "{adgroupid}",
            "creative_id": "{creative}",
            "keyword": "{keyword}",
            "matchtype": "{matchtype}",
            "gclid": "{gclid}"
        }
    }
}
```

---

## 6. Unified Tracking System

### 6.1 Dual-Layer Event Tracking

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         CLIENT-SIDE TRACKING                                     │
│                                                                                  │
│  ┌─────────────────────┐  ┌─────────────────────┐  ┌─────────────────────────┐ │
│  │     Meta Pixel      │  │    Google Tag       │  │   UrbanHive SDK          │ │
│  │     (fbq)           │  │    (gtag)           │  │   (urbanhive.track)      │ │
│  └──────────┬──────────┘  └──────────┬──────────┘  └──────────┬──────────────┘ │
│             │                        │                        │                 │
│             └────────────────────────┼────────────────────────┘                 │
│                                      │                                          │
│                                      ▼                                          │
│                              Browser Events                                     │
│                          (subject to ad blockers)                               │
└─────────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       │ Enhanced Matching
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        SERVER-SIDE EVENT GATEWAY                                 │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────────┐│
│  │                         Event Gateway Endpoint                               ││
│  │                    POST /api/v1/events/gateway                               ││
│  └──────────────────────────────────────────────────────────────────────────────┘│
│                                      │                                          │
│                     ┌────────────────┼────────────────┐                         │
│                     │                │                │                         │
│                     ▼                ▼                ▼                         │
│  ┌─────────────────────┐  ┌─────────────────────┐  ┌─────────────────────────┐ │
│  │  Meta Conversions   │  │  Google Analytics   │  │  Google Ads              │ │
│  │  API (CAPI)         │  │  Measurement Proto  │  │  Offline Conversions     │ │
│  └─────────────────────┘  └─────────────────────┘  └─────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 6.2 Standardized Event Names

```python
# Canonical Event Names (enforced across all platforms)
STANDARD_EVENTS = {
    # Discovery Events
    "ListingView": {
        "description": "User views a listing page",
        "platforms": ["web", "meta", "google"],
        "required_params": ["listing_id", "location_id"],
        "meta_mapping": "ViewContent",
        "google_mapping": "view_item"
    },
    "ListingSearch": {
        "description": "User performs a search",
        "platforms": ["web", "meta", "google"],
        "required_params": ["search_query", "filters"],
        "meta_mapping": "Search",
        "google_mapping": "search"
    },
    
    # Lead Events
    "LeadSubmit": {
        "description": "User submits lead form",
        "platforms": ["web", "meta", "google"],
        "required_params": ["lead_id", "listing_id", "form_type"],
        "meta_mapping": "Lead",
        "google_mapping": "generate_lead"
    },
    "VisitBook": {
        "description": "User books a site visit",
        "platforms": ["web", "meta", "google", "email", "sms"],
        "required_params": ["lead_id", "listing_id", "visit_date"],
        "meta_mapping": "Schedule",
        "google_mapping": "book_appointment"
    },
    
    # Reservation Events
    "ReservationRequest": {
        "description": "User requests to reserve a plot",
        "platforms": ["web", "meta", "google"],
        "required_params": ["lead_id", "listing_id"],
        "meta_mapping": "InitiateCheckout",
        "google_mapping": "begin_checkout"
    },
    
    # AFMS-Confirmed Milestones (True Conversions)
    "DepositCleared": {
        "description": "Deposit payment cleared in AFMS",
        "platforms": ["meta", "google"],
        "required_params": ["deal_id", "listing_id", "amount", "currency"],
        "meta_mapping": "Purchase",
        "google_mapping": "purchase",
        "source": "afms_only",
        "value_field": "amount"
    },
    "FinalPaymentCleared": {
        "description": "Final payment cleared in AFMS",
        "platforms": ["meta", "google"],
        "required_params": ["deal_id", "listing_id", "amount", "currency"],
        "meta_mapping": "Purchase",
        "google_mapping": "purchase",
        "source": "afms_only",
        "value_field": "amount"
    },
    "TransferCompleted": {
        "description": "Title transfer completed",
        "platforms": ["meta", "google"],
        "required_params": ["deal_id", "listing_id"],
        "meta_mapping": "Purchase",
        "google_mapping": "purchase",
        "source": "afms_only"
    }
}
```

### 6.3 AFMS-Gated Conversion Events

```python
class ConversionEventGate:
    """
    Only AFMS-confirmed milestones can trigger true conversion events.
    Prevents inflated ROAS from unconfirmed reservations.
    """
    
    AFMS_GATED_EVENTS = [
        "DepositCleared",
        "FinalPaymentCleared",
        "TransferCompleted"
    ]
    
    def can_emit_event(self, event_name: str, source: str) -> bool:
        """
        Validates that conversion events only come from AFMS.
        """
        if event_name in self.AFMS_GATED_EVENTS:
            if source != "afms":
                raise PermissionError(
                    f"Event '{event_name}' can only be emitted by AFMS. "
                    f"Source '{source}' is not authorized."
                )
        return True
    
    def emit_conversion(self, event_name: str, deal_id: UUID, amount: Decimal):
        """
        Emit conversion event to Meta CAPI and Google Ads.
        Called only by AFMS after payment confirmation.
        """
        from integration_layer.connectors.meta import MetaConversionsAPI
        from integration_layer.connectors.google import GoogleAdsConversions
        
        # Get deal and attribution data
        deal = Deal.objects.get(id=deal_id)
        lead = deal.lead
        listing = deal.listing
        
        # Build event payload
        event_data = {
            "event_name": event_name,
            "event_time": timezone.now().timestamp(),
            "event_source_url": listing.canonical_url,
            "user_data": {
                "em": self.hash_email(lead.email),
                "ph": self.hash_phone(lead.phone),
                "external_id": str(lead.id),
                "client_user_agent": lead.user_agent,
                "client_ip_address": lead.ip_address,
                "fbc": lead.fbclid,  # Facebook click ID
                "fbp": lead.fbp,     # Facebook browser ID
            },
            "custom_data": {
                "value": float(amount),
                "currency": "KES",
                "content_type": "listing",
                "content_ids": [str(listing.id)],
                "listing_id": str(listing.id),
                "deal_id": str(deal.id),
            }
        }
        
        # Send to Meta CAPI
        meta_api = MetaConversionsAPI()
        meta_api.send_event(event_data)
        
        # Send to Google Ads Offline Conversions
        google_api = GoogleAdsConversions()
        google_api.upload_conversion(
            gclid=lead.gclid,
            conversion_action=STANDARD_EVENTS[event_name]["google_mapping"],
            conversion_value=float(amount),
            currency_code="KES",
            conversion_date_time=timezone.now()
        )
```

---

## 7. Lead Management & CRM Integration

### 7.1 Master Lead Record

```python
class MasterLead(models.Model):
    """
    Single source of truth for all lead data.
    Deduplicates deterministically across all touchpoints.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    
    # Deduplication Keys (deterministic matching)
    phone_hash = models.CharField(max_length=64, db_index=True)  # SHA256 of normalized phone
    email_hash = models.CharField(max_length=64, db_index=True)  # SHA256 of normalized email
    national_id_hash = models.CharField(max_length=64, blank=True, db_index=True)
    
    # Contact Information
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20)
    first_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    
    # Consent & Preferences
    marketing_consent = models.BooleanField(default=False)
    email_consent = models.BooleanField(default=False)
    sms_consent = models.BooleanField(default=False)
    whatsapp_consent = models.BooleanField(default=False)
    consent_granted_at = models.DateTimeField(null=True)
    consent_ip = models.GenericIPAddressField(null=True)
    
    # Attribution (First Touch)
    first_touch_source = models.CharField(max_length=50)  # facebook, google, organic
    first_touch_medium = models.CharField(max_length=50)  # cpc, organic, referral
    first_touch_campaign = models.CharField(max_length=255, blank=True)
    first_touch_content = models.CharField(max_length=255, blank=True)
    first_touch_listing_id = models.UUIDField(null=True)
    first_touch_fbclid = models.CharField(max_length=255, blank=True)
    first_touch_gclid = models.CharField(max_length=255, blank=True)
    
    # Pipeline State
    status = models.CharField(max_length=20, choices=[
        ('new', 'New'),
        ('contacted', 'Contacted'),
        ('qualified', 'Qualified'),
        ('site_visit', 'Site Visit'),
        ('negotiation', 'Negotiation'),
        ('converted', 'Converted'),
        ('lost', 'Lost'),
    ], default='new')
    
    # Ownership
    owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='owned_leads')
    owner_assigned_at = models.DateTimeField(null=True)
    
    # Engagement Score
    engagement_score = models.IntegerField(default=0)
    last_engagement_at = models.DateTimeField(null=True)
    
    # Segmentation
    interests = models.JSONField(default=list)  # listing_ids, locations, budget range
    budget_band = models.CharField(max_length=20, blank=True)  # 1m-2m, 2m-5m, 5m+
    preferred_locations = models.JSONField(default=list)  # county/subcounty IDs
    
    # CRM Sync
    crm_id = models.CharField(max_length=255, blank=True, db_index=True)  # HubSpot/Zoho ID
    crm_sync_status = models.CharField(max_length=20, default='pending')
    last_crm_sync = models.DateTimeField(null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['phone_hash']),
            models.Index(fields=['email_hash']),
            models.Index(fields=['status', 'owner']),
            models.Index(fields=['crm_id']),
        ]
    
    @classmethod
    def deduplicate(cls, phone=None, email=None, national_id=None):
        """
        Find existing lead by deterministic keys.
        Returns existing lead or None.
        """
        if phone:
            phone_hash = cls.hash_phone(phone)
            lead = cls.objects.filter(phone_hash=phone_hash).first()
            if lead:
                return lead
        
        if email:
            email_hash = cls.hash_email(email)
            lead = cls.objects.filter(email_hash=email_hash).first()
            if lead:
                return lead
        
        if national_id:
            id_hash = cls.hash_national_id(national_id)
            lead = cls.objects.filter(national_id_hash=id_hash).first()
            if lead:
                return lead
        
        return None
    
    @staticmethod
    def hash_phone(phone):
        normalized = normalize_phone(phone)
        return hashlib.sha256(normalized.encode()).hexdigest()
    
    @staticmethod
    def hash_email(email):
        normalized = email.lower().strip()
        return hashlib.sha256(normalized.encode()).hexdigest()
```

### 7.2 Lead Capture Sources

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                          LEAD CAPTURE SOURCES                                    │
│                                                                                  │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────┐│
│  │ Landing Pages   │  │ Website Forms   │  │ WhatsApp Clicks │  │ Call Requests││
│  │ (utm tracked)   │  │ (contact us)    │  │ (wa.me links)   │  │ (tel: links) ││
│  └────────┬────────┘  └────────┬────────┘  └────────┬────────┘  └──────┬──────┘│
│           │                    │                    │                  │        │
│           └────────────────────┴────────────────────┴──────────────────┘        │
│                                         │                                        │
│                                         ▼                                        │
│           ┌─────────────────────────────────────────────────────────┐           │
│           │              LEAD INGESTION PIPELINE                     │           │
│           │                                                          │           │
│           │  1. Normalize phone/email                                │           │
│           │  2. Check for existing lead (deduplicate)                │           │
│           │  3. Create or merge lead record                          │           │
│           │  4. Capture consent + preferences                        │           │
│           │  5. Store attribution data (UTM, fbclid, gclid)          │           │
│           │  6. Emit LeadSubmit event                                │           │
│           │  7. Sync to CRM                                          │           │
│           │  8. Assign to REMS inbox                                 │           │
│           └─────────────────────────────────────────────────────────┘           │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 8. Meta Business Suite Synchronization

### 8.1 Webhook Subscriptions

```python
META_WEBHOOK_SUBSCRIPTIONS = {
    "ad_account": {
        "events": [
            "campaign.status_changed",
            "campaign.budget_changed",
            "adset.status_changed",
            "adset.budget_changed",
            "adset.targeting_changed",
            "ad.status_changed",
            "ad.creative_changed",
        ],
        "handler": "integration_layer.connectors.meta.webhook.AdAccountWebhookHandler"
    },
    "page": {
        "events": [
            "messages",
            "messaging_postbacks",
            "leadgen",
        ],
        "handler": "integration_layer.connectors.meta.webhook.PageWebhookHandler"
    }
}
```

### 8.2 Scheduled Reconciliation Sync

```python
class MetaReconciliationSync:
    """
    Scheduled sync that compares remote state to local state.
    Runs every 15 minutes and flags differences for review.
    """
    
    @celery.task
    def reconcile_campaigns(self):
        """
        Compare Meta campaigns with local AdJob records.
        """
        from integration_layer.connectors.meta import MetaAdsAPI
        
        meta_api = MetaAdsAPI()
        ad_accounts = AdAccount.objects.filter(platform='meta', is_active=True)
        
        for account in ad_accounts:
            # Fetch remote campaigns
            remote_campaigns = meta_api.get_campaigns(account.platform_id)
            
            for remote in remote_campaigns:
                local = AdJob.objects.filter(
                    platform='meta',
                    platform_id=remote['id']
                ).first()
                
                if not local:
                    # Campaign exists in Meta but not in REMS
                    self.flag_orphaned_campaign(remote, account)
                    continue
                
                # Detect drift
                if local.detect_drift(remote):
                    # Create audit record
                    DriftEvent.objects.create(
                        ad_job=local,
                        platform='meta',
                        local_state=local.compute_platform_checksum(),
                        remote_state=remote,
                        detected_at=timezone.now(),
                        requires_review=True,
                        audit_note=f"Campaign '{remote['name']}' modified in Meta Business Suite"
                    )
                    
                    # Notify admins
                    self.notify_drift_detected(local, remote)
    
    def flag_orphaned_campaign(self, remote_campaign, account):
        """
        Flag campaigns created directly in Meta (not through REMS).
        """
        DriftEvent.objects.create(
            platform='meta',
            platform_id=remote_campaign['id'],
            remote_state=remote_campaign,
            detected_at=timezone.now(),
            is_orphaned=True,
            audit_note=f"Campaign '{remote_campaign['name']}' exists in Meta but not in REMS"
        )
```

### 8.3 Token Rotation (Admin 1/Admin 2 Only)

```python
class OAuthTokenRotation:
    """
    Dual-control token rotation for ad platform OAuth.
    Only Admin 1 and Admin 2 can connect or rotate tokens.
    """
    
    @require_role(['admin_1', 'admin_2'])
    @require_stepup_verification
    def initiate_rotation(self, user, platform):
        """
        Initiate OAuth token rotation.
        Requires step-up verification (WebAuthn/TOTP).
        """
        rotation = TokenRotationRequest.objects.create(
            platform=platform,
            requested_by=user,
            status='pending'
        )
        
        # Log audit event
        AuditEvent.objects.create(
            action='token_rotation_initiated',
            actor=user,
            entity_type='oauth_token',
            entity_id=str(rotation.id),
            details={'platform': platform}
        )
        
        return rotation
    
    @require_role(['admin_1', 'admin_2'])
    @require_different_user
    def complete_rotation(self, user, rotation_id, new_token):
        """
        Complete token rotation with dual control.
        Second admin must approve.
        """
        rotation = TokenRotationRequest.objects.get(id=rotation_id)
        
        if rotation.requested_by == user:
            raise PermissionError("Token rotation requires a different approver")
        
        # Store new token
        OAuthToken.objects.update_or_create(
            platform=rotation.platform,
            defaults={
                'access_token': encrypt(new_token['access_token']),
                'refresh_token': encrypt(new_token.get('refresh_token')),
                'expires_at': new_token['expires_at'],
                'rotated_by': user,
                'rotated_at': timezone.now()
            }
        )
        
        rotation.status = 'completed'
        rotation.approved_by = user
        rotation.approved_at = timezone.now()
        rotation.save()
        
        # Log audit event
        AuditEvent.objects.create(
            action='token_rotation_completed',
            actor=user,
            entity_type='oauth_token',
            entity_id=str(rotation.id),
            details={
                'platform': rotation.platform,
                'initiated_by': str(rotation.requested_by.id)
            }
        )
```

---

## 9. SEO Architecture (47 Kenya Counties)

### 9.1 Location Page Hierarchy

```
/locations/
    ├── /locations/nairobi/                    # County Page
    │   ├── /locations/nairobi/westlands/       # Sub-County Page
    │   ├── /locations/nairobi/langata/
    │   └── /locations/nairobi/embakasi-central/
    │
    ├── /locations/machakos/
    │   ├── /locations/machakos/matatuu/
    │   └── /locations/machakos/athi-river/
    │
    ├── /locations/kiambu/
    │   ├── /locations/kiambu/juja/
    │   ├── /locations/kiambu/ruiru/
    │   └── /locations/kiambu/gatundu/
    │
    └── ... (all 47 counties)
```

### 9.2 Schema Markup for Listings

```json
{
  "@context": "https://schema.org",
  "@type": "RealEstateListing",
  "name": "Prime Plot in Machakos Matatuu - 1/8 Acre",
  "description": "Freehold land for sale in Machakos County...",
  "url": "https://urbanhive.co.ke/listings/machakos-matatuu-plot-a15",
  "offers": {
    "@type": "Offer",
    "price": "1500000",
    "priceCurrency": "KES",
    "availability": "https://schema.org/InStock"
  },
  "geo": {
    "@type": "GeoCoordinates",
    "latitude": "-1.5177",
    "longitude": "37.2634"
  },
  "address": {
    "@type": "PostalAddress",
    "addressLocality": "Matatuu",
    "addressRegion": "Machakos",
    "addressCountry": "KE"
  },
  "size": {
    "@type": "QuantitativeValue",
    "value": 506.25,
    "unitCode": "MTK"
  }
}
```

### 9.3 Content Calendar Integration

```python
class SEOContentCalendar(models.Model):
    """
    Managed content calendar that REMS can execute
    through the same approval and publishing pipeline.
    """
    
    CONTENT_TYPES = [
        ('county_page', 'County Landing Page'),
        ('subcounty_page', 'Sub-County Landing Page'),
        ('blog_post', 'Blog Post'),
        ('area_guide', 'Area Guide'),
        ('market_report', 'Market Report'),
        ('listing_update', 'Listing Content Update'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    content_type = models.CharField(max_length=50, choices=CONTENT_TYPES)
    title = models.CharField(max_length=255)
    target_location = models.ForeignKey('locations.Location', on_delete=models.SET_NULL, null=True)
    target_listing = models.ForeignKey('listings.Listing', on_delete=models.SET_NULL, null=True)
    
    # Content
    seo_brief = models.TextField(blank=True)  # AI-generated brief
    content_draft = models.TextField(blank=True)
    content_final = models.TextField(blank=True)
    
    # Keywords
    primary_keyword = models.CharField(max_length=255)
    secondary_keywords = models.JSONField(default=list)
    
    # Schedule
    scheduled_publish_date = models.DateField()
    
    # Workflow
    status = models.CharField(max_length=20, choices=[
        ('planned', 'Planned'),
        ('brief_created', 'Brief Created'),
        ('in_progress', 'In Progress'),
        ('review', 'In Review'),
        ('approved', 'Approved'),
        ('published', 'Published'),
    ], default='planned')
    
    # Governance
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_content')
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='approved_content')
    
    class Meta:
        ordering = ['scheduled_publish_date']
```

---

## 10. REMS Reporting & Analytics

### 10.1 Ad Platform Insights Ingestion

```python
class AdInsightsIngestion:
    """
    Pulls Meta and Google insights into REMS dashboards.
    """
    
    @celery.task(run_every=timedelta(hours=1))
    def sync_meta_insights(self):
        """
        Hourly sync of Meta Ads insights.
        """
        from integration_layer.connectors.meta import MetaAdsAPI
        
        meta_api = MetaAdsAPI()
        ad_jobs = AdJob.objects.filter(
            platform='meta',
            state__in=['live', 'paused', 'completed']
        )
        
        for job in ad_jobs:
            if not job.platform_id:
                continue
            
            # Fetch insights
            insights = meta_api.get_insights(
                object_id=job.platform_id,
                object_type=job.job_type,
                date_preset='yesterday'
            )
            
            # Store metrics
            AdPerformanceMetric.objects.update_or_create(
                ad_job=job,
                date=insights['date_start'],
                defaults={
                    'impressions': insights.get('impressions', 0),
                    'clicks': insights.get('clicks', 0),
                    'spend': insights.get('spend', 0),
                    'cpc': insights.get('cpc', 0),
                    'cpm': insights.get('cpm', 0),
                    'ctr': insights.get('ctr', 0),
                    'conversions': insights.get('conversions', 0),
                    'conversion_value': insights.get('conversion_value', 0),
                    'roas': insights.get('roas', 0),
                }
            )
```

### 10.2 Dashboard Metrics Model

```python
class PerformanceDashboard:
    """
    REMS dashboard showing conversion rates by source,
    plus funnel drop-offs from click to form to visit to deposit.
    """
    
    def get_source_performance(self, date_range, filters=None):
        """
        Get conversion rates by source (Facebook Ads, Instagram Ads, Google Ads).
        """
        return {
            "sources": [
                {
                    "source": "facebook_ads",
                    "impressions": 150000,
                    "clicks": 4500,
                    "leads": 180,
                    "site_visits": 45,
                    "reservations": 12,
                    "deposits_cleared": 8,
                    "spend": 75000,
                    "cpl": 416.67,  # Cost per lead
                    "cpv": 1666.67,  # Cost per visit
                    "cpa": 9375.00,  # Cost per deposit
                    "roas": 2.4
                },
                {
                    "source": "instagram_ads",
                    "impressions": 200000,
                    "clicks": 6000,
                    "leads": 220,
                    "site_visits": 55,
                    "reservations": 15,
                    "deposits_cleared": 10,
                    "spend": 90000,
                    "cpl": 409.09,
                    "cpv": 1636.36,
                    "cpa": 9000.00,
                    "roas": 2.8
                },
                {
                    "source": "google_ads",
                    "impressions": 80000,
                    "clicks": 2400,
                    "leads": 120,
                    "site_visits": 35,
                    "reservations": 9,
                    "deposits_cleared": 6,
                    "spend": 50000,
                    "cpl": 416.67,
                    "cpv": 1428.57,
                    "cpa": 8333.33,
                    "roas": 3.0
                }
            ]
        }
    
    def get_funnel_dropoffs(self, date_range, listing_id=None, location_id=None):
        """
        Funnel analysis: Click → Form → Visit → Deposit
        """
        return {
            "stages": [
                {"stage": "clicks", "count": 12900, "pct": 100.0},
                {"stage": "form_views", "count": 8000, "pct": 62.0, "dropoff": 38.0},
                {"stage": "leads", "count": 520, "pct": 4.0, "dropoff": 58.0},
                {"stage": "site_visits", "count": 135, "pct": 1.0, "dropoff": 3.0},
                {"stage": "reservations", "count": 36, "pct": 0.28, "dropoff": 0.72},
                {"stage": "deposits_cleared", "count": 24, "pct": 0.19, "dropoff": 0.09},
            ],
            "by_listing": [...],  # Breakdown by listing
            "by_location": [...],  # Breakdown by location
        }
```

### 10.3 RBAC-Scoped Export

```python
class ReportExporter:
    """
    Role-scoped reports with filters and audit logging.
    """
    
    @require_permission('export_reports')
    def export_report(self, user, report_type, filters, format='xlsx'):
        """
        Export report with RBAC filtering.
        """
        # Apply data scope filtering
        data_scope = user.get_data_scope()
        
        if report_type == 'campaign_performance':
            queryset = AdJob.objects.filter(
                listing__location__in=data_scope.locations,
                created_at__range=filters.get('date_range')
            )
        
        # Generate report
        if format == 'xlsx':
            workbook = self.generate_excel(queryset)
        elif format == 'csv':
            workbook = self.generate_csv(queryset)
        elif format == 'gsheet':
            workbook = self.export_to_google_sheets(user, queryset)
        
        # Log export in audit trail
        AuditEvent.objects.create(
            action='report_exported',
            actor=user,
            entity_type='report',
            details={
                'report_type': report_type,
                'filters': filters,
                'format': format,
                'row_count': queryset.count()
            }
        )
        
        return workbook
    
    def export_to_google_sheets(self, user, queryset):
        """
        Export to Google Sheets with RBAC controls.
        Creates read-only sheet when required.
        """
        from integration_layer.connectors.google import GoogleSheetsAPI
        
        sheets_api = GoogleSheetsAPI()
        
        # Check if user has read-only requirement
        if user.requires_readonly_exports():
            sheet = sheets_api.create_readonly_sheet(
                title=f"UrbanHive Report - {timezone.now().date()}",
                data=self.format_for_sheets(queryset)
            )
        else:
            sheet = sheets_api.create_sheet(
                title=f"UrbanHive Report - {timezone.now().date()}",
                data=self.format_for_sheets(queryset)
            )
        
        return sheet
```

---

## 11. AI Copilots in REMS

### 11.1 AI Assistance Framework

```python
class AIAssistant:
    """
    Controlled AI copilots inside REMS and CRM.
    High-impact changes require Admin 1/Admin 2 approval.
    """
    
    AI_CAPABILITIES = {
        # Low-risk (auto-approved)
        "draft_ad_copy": {
            "risk_level": "low",
            "approval_required": False,
            "audit_required": True
        },
        "create_seo_brief": {
            "risk_level": "low",
            "approval_required": False,
            "audit_required": True
        },
        "summarize_weekly_performance": {
            "risk_level": "low",
            "approval_required": False,
            "audit_required": True
        },
        
        # Medium-risk (manager approval)
        "suggest_budget_reallocation": {
            "risk_level": "medium",
            "approval_required": True,
            "approver_role": "marketing_manager",
            "audit_required": True
        },
        "generate_audience_segment": {
            "risk_level": "medium",
            "approval_required": True,
            "approver_role": "marketing_manager",
            "audit_required": True
        },
        
        # High-risk (Admin 1/Admin 2 approval)
        "publish_content": {
            "risk_level": "high",
            "approval_required": True,
            "approver_role": ["admin_1", "admin_2"],
            "audit_required": True
        },
        "modify_ad_spend": {
            "risk_level": "high",
            "approval_required": True,
            "approver_role": ["admin_1", "admin_2"],
            "audit_required": True
        },
        "edit_audience_targeting": {
            "risk_level": "high",
            "approval_required": True,
            "approver_role": ["admin_1", "admin_2"],
            "audit_required": True
        },
        "change_tracking_config": {
            "risk_level": "high",
            "approval_required": True,
            "approver_role": ["admin_1", "admin_2"],
            "audit_required": True
        }
    }
    
    def execute_action(self, user, action, params):
        """
        Execute AI action with governance checks.
        """
        config = self.AI_CAPABILITIES.get(action)
        if not config:
            raise ValueError(f"Unknown AI action: {action}")
        
        # Log action start
        action_log = AIActionLog.objects.create(
            action=action,
            params=params,
            user=user,
            status='pending'
        )
        
        # Check approval requirement
        if config['approval_required']:
            approval = ApprovalRequest.objects.create(
                action_type='ai_action',
                action_name=action,
                action_params=params,
                requested_by=user,
                required_approver_role=config['approver_role']
            )
            action_log.approval_request = approval
            action_log.status = 'awaiting_approval'
            action_log.save()
            
            return {
                "status": "awaiting_approval",
                "approval_id": str(approval.id),
                "message": f"Action '{action}' requires approval from {config['approver_role']}"
            }
        
        # Execute action
        result = self._execute(action, params, user)
        
        action_log.status = 'completed'
        action_log.result = result
        action_log.save()
        
        return result
```

### 11.2 Weekly AI Report Generator

```python
class WeeklyAIReportGenerator:
    """
    AI-generated weekly performance report with actionable recommendations.
    Automatically creates tasks in REMS inbox.
    """
    
    @celery.task(run_every=crontab(day_of_week='monday', hour=9))
    def generate_weekly_report(self):
        """
        Generate weekly AI report comparing planned vs actual performance.
        """
        from integration_layer.ai import AIAnalyzer
        
        # Gather performance data
        performance_data = self.gather_weekly_performance()
        
        # AI Analysis
        analyzer = AIAnalyzer()
        analysis = analyzer.analyze_performance(
            planned=performance_data['planned'],
            actual=performance_data['actual']
        )
        
        # Generate report
        report = WeeklyPerformanceReport.objects.create(
            week_start=performance_data['week_start'],
            week_end=performance_data['week_end'],
            
            # Performance Summary
            total_spend=analysis['total_spend'],
            total_leads=analysis['total_leads'],
            total_visits=analysis['total_visits'],
            total_deposits=analysis['total_deposits'],
            
            # Planned vs Actual
            planned_metrics=performance_data['planned'],
            actual_metrics=performance_data['actual'],
            variance_analysis=analysis['variance'],
            
            # AI Insights
            underperforming_listings=analysis['underperforming_listings'],
            underperforming_locations=analysis['underperforming_locations'],
            recommended_actions=analysis['recommendations'],
            
            generated_at=timezone.now()
        )
        
        # Create tasks for recommendations
        for recommendation in analysis['recommendations']:
            if recommendation['priority'] in ['high', 'critical']:
                self.create_task_for_recommendation(report, recommendation)
        
        return report
    
    def create_task_for_recommendation(self, report, recommendation):
        """
        Create task in REMS inbox with SLA, reminders, and escalation.
        """
        task = REMSTask.objects.create(
            title=recommendation['title'],
            description=recommendation['description'],
            category=recommendation['category'],
            priority=recommendation['priority'],
            
            # Ownership
            assigned_to=self.get_assignee(recommendation),
            created_by_ai=True,
            source_report=report,
            
            # SLA
            sla_hours=self.get_sla_hours(recommendation['priority']),
            due_at=timezone.now() + timedelta(hours=self.get_sla_hours(recommendation['priority'])),
            
            # Escalation
            escalation_path=self.get_escalation_path(recommendation['category']),
            
            # Reminders
            reminder_schedule=[
                timezone.now() + timedelta(hours=24),
                timezone.now() + timedelta(hours=48),
            ]
        )
        
        return task
    
    def get_sla_hours(self, priority):
        return {
            'critical': 4,
            'high': 24,
            'medium': 48,
            'low': 72
        }.get(priority, 48)
```

---

## 12. Remarketing & Nurture System

### 12.1 Lead Nurture States

```python
class NurtureState(models.Model):
    """
    Tracks nurture state for non-converted leads.
    """
    
    lead = models.OneToOneField(MasterLead, on_delete=models.CASCADE, related_name='nurture_state')
    
    # State
    is_active = models.BooleanField(default=True)
    state = models.CharField(max_length=20, choices=[
        ('active', 'Active Nurture'),
        ('suppressed', 'Suppressed'),
        ('converted', 'Converted'),
        ('unsubscribed', 'Unsubscribed'),
        ('after_sales', 'After Sales Track'),
        ('referral', 'Referral Track'),
    ], default='active')
    
    # Suppression
    suppressed_until = models.DateTimeField(null=True)
    suppression_reason = models.CharField(max_length=100, blank=True)
    
    # Segmentation
    segments = models.JSONField(default=list)  # ['machakos_leads', 'budget_2m_5m', 'high_engagement']
    
    # Engagement Scoring
    engagement_score = models.IntegerField(default=0)
    last_email_opened = models.DateTimeField(null=True)
    last_sms_clicked = models.DateTimeField(null=True)
    last_ad_clicked = models.DateTimeField(null=True)
    
    # Consent
    email_consent = models.BooleanField(default=False)
    sms_consent = models.BooleanField(default=False)
    whatsapp_consent = models.BooleanField(default=False)
    
    updated_at = models.DateTimeField(auto_now=True)


class NurtureSegment(models.Model):
    """
    Segment definition for nurture campaigns.
    Synced to email, SMS, and ad audiences.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    
    # Criteria
    criteria = models.JSONField(default=dict)
    # Example: {
    #   "listing_interests": ["machakos", "kiambu"],
    #   "budget_band": "2m_5m",
    #   "engagement_score_min": 50,
    #   "last_activity_days": 30
    # }
    
    # Sync destinations
    sync_to_email = models.BooleanField(default=True)
    sync_to_sms = models.BooleanField(default=True)
    sync_to_meta_audience = models.BooleanField(default=True)
    sync_to_google_audience = models.BooleanField(default=True)
    
    # Platform IDs
    meta_audience_id = models.CharField(max_length=100, blank=True)
    google_audience_id = models.CharField(max_length=100, blank=True)
    
    # Stats
    member_count = models.IntegerField(default=0)
    last_synced_at = models.DateTimeField(null=True)
    
    class Meta:
        ordering = ['name']
```

---

## 13. Customer Journey Optimization

### 13.1 Fast Page Performance

```python
PAGE_PERFORMANCE_TARGETS = {
    "listing_page": {
        "lcp": 2.5,  # Largest Contentful Paint (seconds)
        "fid": 100,  # First Input Delay (ms)
        "cls": 0.1,  # Cumulative Layout Shift
        "ttfb": 200, # Time to First Byte (ms)
    },
    "search_results": {
        "lcp": 2.0,
        "fid": 100,
        "cls": 0.05,
        "ttfb": 150,
    },
    "landing_page": {
        "lcp": 1.5,  # Faster for ads
        "fid": 50,
        "cls": 0.05,
        "ttfb": 100,
    }
}

CACHING_STRATEGY = {
    "search_index": {
        "backend": "elasticsearch",
        "ttl": 60,  # 1 minute
        "invalidation": "on_listing_change"
    },
    "listing_detail": {
        "backend": "redis",
        "ttl": 300,  # 5 minutes
        "invalidation": "on_listing_change"
    },
    "location_pages": {
        "backend": "cdn",
        "ttl": 3600,  # 1 hour
        "invalidation": "daily_refresh"
    }
}
```

### 13.2 Progressive Profiling Forms

```python
class ProgressiveForm:
    """
    Short forms that collect minimal data initially,
    then progressively collect more on subsequent visits.
    """
    
    FORM_STAGES = {
        "stage_1": {
            "fields": ["phone"],  # Minimum for contact
            "required": True
        },
        "stage_2": {
            "fields": ["email", "name"],
            "required": False,
            "trigger": "second_visit"
        },
        "stage_3": {
            "fields": ["budget_range", "timeline"],
            "required": False,
            "trigger": "after_site_visit_booked"
        }
    }
    
    def get_form_fields(self, lead):
        """
        Return form fields based on lead's current profile completeness.
        """
        if not lead:
            return self.FORM_STAGES["stage_1"]["fields"]
        
        missing_fields = []
        if not lead.email:
            missing_fields.extend(self.FORM_STAGES["stage_2"]["fields"])
        if not lead.budget_band:
            missing_fields.extend(self.FORM_STAGES["stage_3"]["fields"])
        
        return missing_fields[:3]  # Max 3 fields per form
```

### 13.3 Client Portal

```python
class ClientPortal:
    """
    Self-service portal for clients with active deals.
    """
    
    PORTAL_FEATURES = {
        "documents": {
            "receipts": True,
            "contracts": True,
            "title_documents": True,  # After transfer
        },
        "schedules": {
            "payment_schedule": True,
            "site_visit_history": True,
            "upcoming_appointments": True,
        },
        "actions": {
            "download_receipt": True,
            "request_statement": True,
            "schedule_callback": True,
            "submit_query": True,
        }
    }
```

---

## 14. Implementation Checklist

### Phase 1: Foundation (Week 1-2)
- [ ] Create canonical URL generator service
- [ ] Implement LandingPageVariant model
- [ ] Build publication pipeline
- [ ] Set up standardized event names

### Phase 2: Tracking (Week 3-4)
- [ ] Implement server-side event gateway
- [ ] Configure Meta CAPI integration
- [ ] Configure Google Ads offline conversions
- [ ] Set up AFMS-gated conversion events

### Phase 3: Ad Platform (Week 5-6)
- [ ] Build AdJob → Meta Campaign sync
- [ ] Implement webhook subscriptions
- [ ] Create reconciliation sync job
- [ ] Set up drift detection

### Phase 4: CRM & Leads (Week 7-8)
- [ ] Implement MasterLead deduplication
- [ ] Build lead ingestion pipeline
- [ ] Configure CRM sync (HubSpot/Zoho)
- [ ] Set up REMS operational inbox

### Phase 5: SEO & Content (Week 9-10)
- [ ] Generate 47 county pages
- [ ] Create subcounty pages
- [ ] Implement schema markup
- [ ] Build content calendar system

### Phase 6: Analytics & Reporting (Week 11-12)
- [ ] Build ad insights ingestion
- [ ] Create REMS dashboards
- [ ] Implement RBAC-scoped exports
- [ ] Set up Google Sheets connector

### Phase 7: AI & Automation (Week 13-14)
- [ ] Implement AI copilot framework
- [ ] Build weekly report generator
- [ ] Create task automation system
- [ ] Set up escalation rules

---

**Document Version:** 2.0  
**Last Updated:** December 2024  
**Status:** Production Architecture Specification









