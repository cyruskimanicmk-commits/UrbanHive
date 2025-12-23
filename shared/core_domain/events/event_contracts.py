"""
Unified Event Contracts.

Standardized event schema for web, ads, email, SMS, and server-side tracking.

Event Contract Design:
- REMS requests actions (ReservationRequested, DepositRequested)
- AFMS confirms cleared funds milestones (DepositCleared, FinalPaymentCleared)
- Inventory status changes ONLY from AFMS confirmations (Reserved, SoldComplete)

All events tie to: ListingId, LocationId, LeadId, DealId for reliable drill-downs.
"""
import uuid
import hashlib
from enum import Enum
from datetime import datetime
from dataclasses import dataclass, field, asdict
from typing import Optional, Dict, Any, List


class EventSource(str, Enum):
    """Source system emitting the event."""
    WEBSITE = "website"
    LANDING_PAGE = "landing_page"
    REMS = "rems"
    AFMS = "afms"
    CRM = "crm"
    EMAIL = "email"
    SMS = "sms"
    META_ADS = "meta_ads"
    GOOGLE_ADS = "google_ads"
    WHATSAPP = "whatsapp"


class EventCategory(str, Enum):
    """Event category for routing and processing."""
    TRACKING = "tracking"  # ListingView, PageView, Click
    LEAD = "lead"  # LeadSubmit, LeadQualified
    SALES = "sales"  # VisitBook, ReservationRequest
    FINANCE = "finance"  # DepositCleared, FinalPaymentCleared
    MARKETING = "marketing"  # CampaignPublished, AdSpendChanged
    SYSTEM = "system"  # HealthCheck, Reconciliation


class EventName(str, Enum):
    """
    Standardized event names across all channels.
    
    Naming convention: VerbNoun (e.g., ListingView, LeadSubmit)
    """
    # Tracking Events (Website/Landing Page)
    PAGE_VIEW = "PageView"
    LISTING_VIEW = "ListingView"
    SEARCH_PERFORMED = "SearchPerformed"
    FILTER_APPLIED = "FilterApplied"
    MEDIA_VIEWED = "MediaViewed"
    SHARE_CLICKED = "ShareClicked"
    
    # Lead Events
    LEAD_SUBMIT = "LeadSubmit"
    LEAD_QUALIFIED = "LeadQualified"
    LEAD_ASSIGNED = "LeadAssigned"
    LEAD_CONTACTED = "LeadContacted"
    LEAD_NURTURED = "LeadNurtured"
    
    # Sales Pipeline Events (REMS Originated)
    VISIT_BOOKED = "VisitBooked"
    VISIT_COMPLETED = "VisitCompleted"
    VISIT_CANCELLED = "VisitCancelled"
    RESERVATION_REQUESTED = "ReservationRequested"
    DEPOSIT_REQUESTED = "DepositRequested"
    PAYMENT_REQUESTED = "PaymentRequested"
    
    # Finance Events (AFMS Originated ONLY)
    DEPOSIT_CLEARED = "DepositCleared"
    INSTALLMENT_CLEARED = "InstallmentCleared"
    FINAL_PAYMENT_CLEARED = "FinalPaymentCleared"
    PAYMENT_RECONCILED = "PaymentReconciled"
    REFUND_PROCESSED = "RefundProcessed"
    
    # Inventory State Events (Driven by AFMS Confirmations)
    PLOT_RESERVED = "PlotReserved"
    PLOT_RELEASED = "PlotReleased"
    SALE_COMPLETED = "SaleCompleted"
    TRANSFER_COMPLETED = "TransferCompleted"
    
    # Marketing Events
    CAMPAIGN_CREATED = "CampaignCreated"
    CAMPAIGN_PUBLISHED = "CampaignPublished"
    AD_SPEND_CHANGED = "AdSpendChanged"
    AUDIENCE_UPDATED = "AudienceUpdated"
    CONTENT_PUBLISHED = "ContentPublished"
    
    # Messaging Events
    EMAIL_SENT = "EmailSent"
    EMAIL_OPENED = "EmailOpened"
    EMAIL_CLICKED = "EmailClicked"
    EMAIL_BOUNCED = "EmailBounced"
    SMS_SENT = "SmsSent"
    SMS_DELIVERED = "SmsDelivered"
    WHATSAPP_MESSAGE_SENT = "WhatsappMessageSent"


# Events that can ONLY originate from AFMS (authoritative finance milestones)
AFMS_ONLY_EVENTS = frozenset([
    EventName.DEPOSIT_CLEARED,
    EventName.INSTALLMENT_CLEARED,
    EventName.FINAL_PAYMENT_CLEARED,
    EventName.PAYMENT_RECONCILED,
    EventName.REFUND_PROCESSED,
])

# Events that trigger inventory state changes (must come from AFMS confirmations)
INVENTORY_STATE_EVENTS = frozenset([
    EventName.PLOT_RESERVED,  # Triggered after DepositCleared
    EventName.SALE_COMPLETED,  # Triggered after FinalPaymentCleared
    EventName.TRANSFER_COMPLETED,  # Triggered after full title transfer
])


@dataclass
class Attribution:
    """Attribution context for event tracking."""
    utm_source: Optional[str] = None
    utm_medium: Optional[str] = None
    utm_campaign: Optional[str] = None
    utm_content: Optional[str] = None
    utm_term: Optional[str] = None
    gclid: Optional[str] = None  # Google Click ID
    fbclid: Optional[str] = None  # Facebook Click ID
    ttclid: Optional[str] = None  # TikTok Click ID
    li_fat_id: Optional[str] = None  # LinkedIn Click ID
    referrer: Optional[str] = None
    landing_page_variant_id: Optional[str] = None


@dataclass
class UserContext:
    """User context for the event."""
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    device_fingerprint: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    consent_granted: bool = False
    consent_types: List[str] = field(default_factory=list)


@dataclass
class EntityContext:
    """
    Entity context for drill-down reliability.
    
    Every event MUST include relevant entity IDs for attribution tracking.
    """
    listing_id: Optional[str] = None
    plot_id: Optional[str] = None
    deal_id: Optional[str] = None
    lead_id: Optional[str] = None
    customer_id: Optional[str] = None
    location_id: Optional[str] = None
    project_id: Optional[str] = None
    campaign_id: Optional[str] = None
    ad_set_id: Optional[str] = None
    ad_id: Optional[str] = None
    receipt_id: Optional[str] = None


@dataclass
class CanonicalEvent:
    """
    Base canonical event structure.
    
    All events across web, ads, email, SMS follow this schema.
    """
    event_name: EventName
    event_category: EventCategory
    source: EventSource
    entity_context: EntityContext
    
    # Timing
    event_time: datetime = field(default_factory=datetime.utcnow)
    
    # Idempotency and correlation
    idempotency_key: str = field(default_factory=lambda: str(uuid.uuid4()))
    correlation_id: Optional[str] = None
    
    # Attribution and user context
    attribution: Optional[Attribution] = None
    user_context: Optional[UserContext] = None
    
    # Custom event data
    properties: Dict[str, Any] = field(default_factory=dict)
    
    # Schema versioning
    schema_version: str = "1.0.0"
    
    def __post_init__(self):
        """Validate event based on source and name."""
        if self.event_name in AFMS_ONLY_EVENTS and self.source != EventSource.AFMS:
            raise ValueError(
                f"Event {self.event_name.value} can ONLY originate from AFMS"
            )
    
    def generate_dedup_key(self) -> str:
        """Generate deterministic deduplication key."""
        components = [
            self.event_name.value,
            self.idempotency_key,
            str(self.event_time.timestamp()),
        ]
        return hashlib.sha256("|".join(components).encode()).hexdigest()[:32]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "eventName": self.event_name.value,
            "eventCategory": self.event_category.value,
            "source": self.source.value,
            "entityContext": asdict(self.entity_context),
            "eventTime": self.event_time.isoformat(),
            "idempotencyKey": self.idempotency_key,
            "correlationId": self.correlation_id,
            "attribution": asdict(self.attribution) if self.attribution else None,
            "userContext": asdict(self.user_context) if self.user_context else None,
            "properties": self.properties,
            "schemaVersion": self.schema_version,
            "dedupKey": self.generate_dedup_key(),
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CanonicalEvent":
        """Create event from dictionary."""
        return cls(
            event_name=EventName(data["eventName"]),
            event_category=EventCategory(data["eventCategory"]),
            source=EventSource(data["source"]),
            entity_context=EntityContext(**data["entityContext"]),
            event_time=datetime.fromisoformat(data["eventTime"]),
            idempotency_key=data["idempotencyKey"],
            correlation_id=data.get("correlationId"),
            attribution=Attribution(**data["attribution"]) if data.get("attribution") else None,
            user_context=UserContext(**data["userContext"]) if data.get("userContext") else None,
            properties=data.get("properties", {}),
            schema_version=data.get("schemaVersion", "1.0.0"),
        )


# Event Builders for Common Scenarios
def create_listing_view_event(
    listing_id: str,
    location_id: str,
    session_id: str,
    source: EventSource = EventSource.WEBSITE,
    attribution: Optional[Attribution] = None,
    properties: Optional[Dict[str, Any]] = None,
) -> CanonicalEvent:
    """Create a ListingView event."""
    return CanonicalEvent(
        event_name=EventName.LISTING_VIEW,
        event_category=EventCategory.TRACKING,
        source=source,
        entity_context=EntityContext(
            listing_id=listing_id,
            location_id=location_id,
        ),
        user_context=UserContext(session_id=session_id),
        attribution=attribution,
        properties=properties or {},
    )


def create_lead_submit_event(
    lead_id: str,
    listing_id: Optional[str],
    location_id: Optional[str],
    source: EventSource,
    attribution: Optional[Attribution] = None,
    properties: Optional[Dict[str, Any]] = None,
) -> CanonicalEvent:
    """Create a LeadSubmit event."""
    return CanonicalEvent(
        event_name=EventName.LEAD_SUBMIT,
        event_category=EventCategory.LEAD,
        source=source,
        entity_context=EntityContext(
            lead_id=lead_id,
            listing_id=listing_id,
            location_id=location_id,
        ),
        attribution=attribution,
        properties=properties or {},
    )


def create_deposit_cleared_event(
    receipt_id: str,
    deal_id: str,
    customer_id: str,
    listing_id: str,
    amount: float,
    currency: str = "KES",
) -> CanonicalEvent:
    """
    Create a DepositCleared event.
    
    MUST originate from AFMS only.
    Triggers PlotReserved state change.
    """
    return CanonicalEvent(
        event_name=EventName.DEPOSIT_CLEARED,
        event_category=EventCategory.FINANCE,
        source=EventSource.AFMS,  # Enforced
        entity_context=EntityContext(
            receipt_id=receipt_id,
            deal_id=deal_id,
            customer_id=customer_id,
            listing_id=listing_id,
        ),
        properties={
            "amount": amount,
            "currency": currency,
            "milestone": "deposit",
        },
    )


def create_final_payment_cleared_event(
    receipt_id: str,
    deal_id: str,
    customer_id: str,
    listing_id: str,
    total_paid: float,
    currency: str = "KES",
) -> CanonicalEvent:
    """
    Create a FinalPaymentCleared event.
    
    MUST originate from AFMS only.
    Triggers SaleCompleted state change.
    """
    return CanonicalEvent(
        event_name=EventName.FINAL_PAYMENT_CLEARED,
        event_category=EventCategory.FINANCE,
        source=EventSource.AFMS,  # Enforced
        entity_context=EntityContext(
            receipt_id=receipt_id,
            deal_id=deal_id,
            customer_id=customer_id,
            listing_id=listing_id,
        ),
        properties={
            "total_paid": total_paid,
            "currency": currency,
            "milestone": "final_payment",
        },
    )


def create_offline_conversion_event(
    deal_id: str,
    customer_id: str,
    listing_id: str,
    receipt_id: str,
    conversion_value: float,
    currency: str = "KES",
    attribution: Optional[Attribution] = None,
) -> CanonicalEvent:
    """
    Create event for uploading offline conversions to Meta/Google.
    
    Only created from AFMS reconciled milestones.
    Ensures ROAS decisions rely on actual reconciled outcomes.
    """
    return CanonicalEvent(
        event_name=EventName.PAYMENT_RECONCILED,
        event_category=EventCategory.FINANCE,
        source=EventSource.AFMS,
        entity_context=EntityContext(
            deal_id=deal_id,
            customer_id=customer_id,
            listing_id=listing_id,
            receipt_id=receipt_id,
        ),
        attribution=attribution,
        properties={
            "conversion_value": conversion_value,
            "currency": currency,
            "is_offline_conversion": True,
        },
    )









