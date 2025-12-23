# Event Capture Patterns
## Local and Offline Event Capture with Idempotency

---

## Overview

This document defines the event capture patterns for REMS and AFMS to ensure reliable, idempotent event streaming to the Analytics and ML Data Platform, even in offline scenarios.

---

## 1. REMS Event Outbox Pattern

### Pattern: Transactional Outbox

**Purpose:** Ensure events are captured reliably even if REMS is offline

**Implementation:**

```python
# REMS: models/event_outbox.py
from django.db import models, transaction
import uuid
import json

class EventOutbox(models.Model):
    """
    Transactional outbox for reliable event publishing
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_type = models.CharField(max_length=100)
    aggregate_id = models.UUIDField()  # ListingId, DealId, etc.
    payload = models.JSONField()
    idempotency_key = models.UUIDField(unique=True)
    correlation_id = models.UUIDField()
    status = models.CharField(
        max_length=50,
        choices=[
            ('pending', 'Pending'),
            ('publishing', 'Publishing'),
            ('published', 'Published'),
            ('failed', 'Failed')
        ],
        default='pending'
    )
    retry_count = models.IntegerField(default=0)
    max_retries = models.IntegerField(default=10)
    error_message = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)
    last_retry_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'event_outbox'
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['idempotency_key']),
            models.Index(fields=['correlation_id']),
        ]
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.event_type} - {self.status}"

# REMS: services/event_publisher.py
from django.db import transaction
from .models import EventOutbox
import uuid
from datetime import datetime

class EventPublisher:
    """
    Publishes events to outbox within transaction
    """
    
    @staticmethod
    @transaction.atomic
    def publish_event(event_type, aggregate_id, payload, correlation_id=None):
        """
        Publish event to outbox within transaction
        """
        idempotency_key = uuid.uuid4()
        correlation_id = correlation_id or uuid.uuid4()
        
        event = EventOutbox.objects.create(
            event_type=event_type,
            aggregate_id=aggregate_id,
            payload=payload,
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
            status='pending'
        )
        
        return event
    
    @staticmethod
    def publish_listing_created(listing_id, listing_data):
        """Publish ListingCreated event"""
        payload = {
            "listingId": str(listing_id),
            "plotId": str(listing_data.get('plot_id')),
            "projectId": str(listing_data.get('project_id')),
            "title": listing_data.get('title'),
            "priceKes": float(listing_data.get('price_kes', 0)),
            "status": listing_data.get('status'),
            "publishedAt": listing_data.get('published_at'),
            "publishedBy": str(listing_data.get('published_by'))
        }
        
        return EventPublisher.publish_event(
            event_type="ListingCreated",
            aggregate_id=listing_id,
            payload=payload
        )
    
    @staticmethod
    def publish_deal_approved(deal_id, deal_data):
        """Publish DealApproved event"""
        payload = {
            "dealId": str(deal_id),
            "customerId": str(deal_data.get('customer_id')),
            "listingId": str(deal_data.get('listing_id')),
            "plotId": str(deal_data.get('plot_id')),
            "projectId": str(deal_data.get('project_id')),
            "totalPriceKes": float(deal_data.get('total_price_kes', 0)),
            "depositAmountKes": float(deal_data.get('deposit_amount_kes', 0)),
            "status": deal_data.get('status'),
            "salesStage": deal_data.get('sales_stage'),
            "employeeId": str(deal_data.get('employee_id'))
        }
        
        return EventPublisher.publish_event(
            event_type="DealApproved",
            aggregate_id=deal_id,
            payload=payload
        )

# REMS: workers/event_publisher_worker.py
from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from services.event_publisher import EventOutbox
from integration_layer.client import IntegrationLayerClient
import logging

logger = logging.getLogger(__name__)

@shared_task
def publish_pending_events():
    """
    Background worker: Publish pending events from outbox
    """
    # Get pending events (oldest first)
    pending_events = EventOutbox.objects.filter(
        status='pending'
    ).order_by('created_at')[:100]
    
    client = IntegrationLayerClient()
    
    for event in pending_events:
        try:
            # Mark as publishing
            event.status = 'publishing'
            event.save(update_fields=['status'])
            
            # Publish to Integration Layer
            response = client.publish_event(
                event_type=event.event_type,
                aggregate_id=event.aggregate_id,
                payload=event.payload,
                idempotency_key=event.idempotency_key,
                correlation_id=event.correlation_id
            )
            
            if response.get('status') == 'accepted':
                # Mark as published
                event.status = 'published'
                event.published_at = timezone.now()
                event.save(update_fields=['status', 'published_at'])
                logger.info(f"Published event {event.id}")
            else:
                raise Exception(f"Event rejected: {response.get('reason')}")
                
        except Exception as e:
            # Handle failure
            event.status = 'failed'
            event.retry_count += 1
            event.last_retry_at = timezone.now()
            event.error_message = str(e)
            event.save(update_fields=['status', 'retry_count', 'last_retry_at', 'error_message'])
            
            # Retry logic
            if event.retry_count < event.max_retries:
                # Exponential backoff
                delay_seconds = 2 ** event.retry_count
                publish_pending_events.apply_async(
                    args=[],
                    countdown=delay_seconds
                )
            else:
                logger.error(f"Event {event.id} failed after {event.max_retries} retries")
                # Send to dead letter queue
                send_to_dlq(event)

@shared_task
def retry_failed_events():
    """
    Retry failed events (manual trigger or scheduled)
    """
    failed_events = EventOutbox.objects.filter(
        status='failed',
        retry_count__lt=models.F('max_retries'),
        last_retry_at__lt=timezone.now() - timedelta(hours=1)  # Wait 1 hour before retry
    )
    
    for event in failed_events:
        event.status = 'pending'
        event.save(update_fields=['status'])
        publish_pending_events.delay()
```

---

## 2. AFMS Append-Only Journal Pattern

### Pattern: Event Sourcing with Append-Only Journal

**Purpose:** Immutable audit trail of all financial events

**Implementation:**

```python
# AFMS: models/finance_journal.py
from django.db import models
import uuid
import hashlib
import json

class FinanceJournal(models.Model):
    """
    Append-only journal for financial events
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    journal_id = models.UUIDField(null=True, blank=True)  # Canonical journal ID
    event_type = models.CharField(max_length=100)  # JournalPosted, ReceiptGenerated, etc.
    aggregate_id = models.UUIDField()  # ReceiptId, InvoiceId, JournalId
    payload = models.JSONField()
    idempotency_key = models.UUIDField(unique=True)
    correlation_id = models.UUIDField()
    hash = models.CharField(max_length=64)  # SHA-256 of payload
    source_module = models.CharField(max_length=50, default='AFMS')
    schema_version = models.CharField(max_length=20, default='1.0.0')
    created_at = models.DateTimeField(auto_now_add=True)
    published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'finance_journal'
        indexes = [
            models.Index(fields=['journal_id']),
            models.Index(fields=['idempotency_key']),
            models.Index(fields=['correlation_id']),
            models.Index(fields=['event_type', 'created_at']),
            models.Index(fields=['published', 'created_at']),
        ]
        ordering = ['created_at']
    
    def save(self, *args, **kwargs):
        # Compute hash before saving
        if not self.hash:
            payload_str = json.dumps(self.payload, sort_keys=True)
            self.hash = hashlib.sha256(payload_str.encode()).hexdigest()
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.event_type} - {self.aggregate_id}"

# AFMS: services/finance_event_recorder.py
from django.db import transaction
from .models import FinanceJournal
import uuid

class FinanceEventRecorder:
    """
    Records financial events to append-only journal
    """
    
    @staticmethod
    @transaction.atomic
    def record_event(event_type, aggregate_id, payload, journal_id=None, correlation_id=None):
        """
        Record event to append-only journal
        """
        idempotency_key = uuid.uuid4()
        correlation_id = correlation_id or uuid.uuid4()
        
        journal_entry = FinanceJournal.objects.create(
            journal_id=journal_id,
            event_type=event_type,
            aggregate_id=aggregate_id,
            payload=payload,
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
            published=False
        )
        
        return journal_entry
    
    @staticmethod
    def record_journal_posted(journal_id, journal_data):
        """Record JournalPosted event"""
        payload = {
            "journalId": str(journal_id),
            "postingDate": journal_data.get('posting_date').isoformat(),
            "projectId": str(journal_data.get('project_id')),
            "departmentCode": journal_data.get('department_code'),
            "journalType": journal_data.get('journal_type'),
            "accountFromCode": journal_data.get('account_from_code'),
            "accountToCode": journal_data.get('account_to_code'),
            "debitAmountKes": float(journal_data.get('debit_amount_kes', 0)),
            "creditAmountKes": float(journal_data.get('credit_amount_kes', 0)),
            "description": journal_data.get('description'),
            "sourceDocumentId": str(journal_data.get('source_document_id')),
            "sourceDocumentType": journal_data.get('source_document_type'),
            "status": journal_data.get('status'),
            "approvedBy": str(journal_data.get('approved_by'))
        }
        
        return FinanceEventRecorder.record_event(
            event_type="JournalPosted",
            aggregate_id=journal_id,
            payload=payload,
            journal_id=journal_id
        )
    
    @staticmethod
    def record_receipt_generated(receipt_id, receipt_data):
        """Record ReceiptGenerated event"""
        payload = {
            "receiptId": str(receipt_id),
            "dealId": str(receipt_data.get('deal_id')),
            "customerId": str(receipt_data.get('customer_id')),
            "amountKes": float(receipt_data.get('amount_kes', 0)),
            "paymentMethod": receipt_data.get('payment_method'),
            "mpesaReceiptNumber": receipt_data.get('mpesa_receipt_number'),
            "bankReference": receipt_data.get('bank_reference'),
            "receivedAt": receipt_data.get('received_at').isoformat()
        }
        
        return FinanceEventRecorder.record_event(
            event_type="ReceiptGenerated",
            aggregate_id=receipt_id,
            payload=payload
        )

# AFMS: workers/finance_journal_publisher.py
from celery import shared_task
from django.utils import timezone
from .models import FinanceJournal
from integration_layer.client import IntegrationLayerClient
import logging

logger = logging.getLogger(__name__)

@shared_task
def publish_finance_journal_entries():
    """
    Background worker: Publish unpublished journal entries
    """
    unpublished_entries = FinanceJournal.objects.filter(
        published=False
    ).order_by('created_at')[:100]
    
    client = IntegrationLayerClient()
    
    for entry in unpublished_entries:
        try:
            # Publish to Integration Layer
            response = client.publish_event(
                event_type=entry.event_type,
                aggregate_id=entry.aggregate_id,
                payload=entry.payload,
                idempotency_key=entry.idempotency_key,
                correlation_id=entry.correlation_id,
                source_system='AFMS'
            )
            
            if response.get('status') == 'accepted':
                # Mark as published
                entry.published = True
                entry.published_at = timezone.now()
                entry.save(update_fields=['published', 'published_at'])
                logger.info(f"Published journal entry {entry.id}")
            else:
                logger.warning(f"Journal entry {entry.id} rejected: {response.get('reason')}")
                
        except Exception as e:
            logger.error(f"Failed to publish journal entry {entry.id}: {str(e)}")
            # Will retry on next run
```

---

## 3. Idempotency Enforcement

### Integration Layer Idempotency

**Purpose:** Prevent duplicate events from poisoning training data

**Implementation:**

```python
# Integration Layer: services/idempotency_service.py
from django.db import models
import uuid
from datetime import timedelta
from django.utils import timezone

class IdempotencyKey(models.Model):
    """
    Tracks processed idempotency keys
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    idempotency_key = models.UUIDField(unique=True)
    event_type = models.CharField(max_length=100)
    aggregate_id = models.UUIDField()
    processed_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    
    class Meta:
        db_table = 'idempotency_keys'
        indexes = [
            models.Index(fields=['idempotency_key']),
            models.Index(fields=['expires_at']),
        ]
    
    def save(self, *args, **kwargs):
        if not self.expires_at:
            # Expire after 24 hours
            self.expires_at = timezone.now() + timedelta(hours=24)
        super().save(*args, **kwargs)

class IdempotencyService:
    """
    Enforces idempotency for event processing
    """
    
    @staticmethod
    def is_duplicate(idempotency_key):
        """Check if idempotency key already processed"""
        return IdempotencyKey.objects.filter(
            idempotency_key=idempotency_key
        ).exists()
    
    @staticmethod
    def record_processed(idempotency_key, event_type, aggregate_id):
        """Record processed idempotency key"""
        IdempotencyKey.objects.create(
            idempotency_key=idempotency_key,
            event_type=event_type,
            aggregate_id=aggregate_id
        )
    
    @staticmethod
    def cleanup_expired():
        """Clean up expired idempotency keys"""
        expired = IdempotencyKey.objects.filter(
            expires_at__lt=timezone.now()
        )
        count = expired.count()
        expired.delete()
        return count
```

---

## 4. Offline Sync Strategy

### REMS Offline Sync

**Scenario:** REMS is offline (no internet connection)

**Behavior:**
1. Events written to outbox (within transaction)
2. Outbox marked as `pending`
3. When connection restored:
   - Background worker picks up pending events
   - Publishes to Integration Layer
   - Marks as `published`

**Sync Process:**
```python
# REMS: services/offline_sync.py
class OfflineSyncService:
    """
    Handles offline event sync
    """
    
    @staticmethod
    def sync_pending_events():
        """Sync all pending events when connection restored"""
        pending_count = EventOutbox.objects.filter(status='pending').count()
        
        if pending_count > 0:
            # Trigger background worker
            publish_pending_events.delay()
            return pending_count
        return 0
    
    @staticmethod
    def get_sync_status():
        """Get sync status"""
        return {
            'pending': EventOutbox.objects.filter(status='pending').count(),
            'publishing': EventOutbox.objects.filter(status='publishing').count(),
            'published': EventOutbox.objects.filter(status='published').count(),
            'failed': EventOutbox.objects.filter(status='failed').count()
        }
```

---

## 5. Event Snapshot Pattern

### Periodic Snapshots

**Purpose:** Capture state snapshots for point-in-time analysis

**Implementation:**

```python
# Integration Layer: services/snapshot_service.py
class SnapshotService:
    """
    Creates periodic snapshots of entity state
    """
    
    @staticmethod
    def create_listing_snapshot(listing_id):
        """Create snapshot of listing state"""
        listing = get_listing_from_rems(listing_id)
        
        snapshot = {
            "snapshot_id": uuid.uuid4(),
            "entity_type": "Listing",
            "entity_id": listing_id,
            "snapshot_date": timezone.now().isoformat(),
            "state": {
                "status": listing.status,
                "price_kes": listing.price_kes,
                "visibility": listing.visibility,
                "demand_score": listing.demand_score,
                "view_count": listing.view_count,
                "inquiry_count": listing.inquiry_count
            },
            "canonical_ids": {
                "listing_id": listing_id,
                "plot_id": listing.plot_id,
                "project_id": listing.project_id
            }
        }
        
        # Store in Raw Zone
        store_snapshot_in_raw_zone(snapshot)
        
        return snapshot
    
    @staticmethod
    def create_deal_snapshot(deal_id):
        """Create snapshot of deal state"""
        deal = get_deal_from_rems(deal_id)
        
        snapshot = {
            "snapshot_id": uuid.uuid4(),
            "entity_type": "Deal",
            "entity_id": deal_id,
            "snapshot_date": timezone.now().isoformat(),
            "state": {
                "status": deal.status,
                "sales_stage": deal.sales_stage,
                "total_price_kes": deal.total_price_kes,
                "deposit_amount_kes": deal.deposit_amount_kes,
                "paid_amount_kes": deal.paid_amount_kes,
                "outstanding_amount_kes": deal.outstanding_amount_kes
            },
            "canonical_ids": {
                "deal_id": deal_id,
                "customer_id": deal.customer_id,
                "listing_id": deal.listing_id,
                "plot_id": deal.plot_id
            }
        }
        
        # Store in Raw Zone
        store_snapshot_in_raw_zone(snapshot)
        
        return snapshot
```

**Snapshot Schedule:**
- **Daily**: All active listings, deals, customers
- **Hourly**: Critical entities (high-value deals, active campaigns)
- **On-Demand**: Before/after major state changes

---

## 6. Event Validation

### Schema Validation

**Purpose:** Ensure events match canonical schema before storage

**Implementation:**

```python
# Integration Layer: services/event_validator.py
from jsonschema import validate, ValidationError

CANONICAL_SCHEMA = {
    "type": "object",
    "required": ["event_type", "aggregate_id", "payload", "idempotency_key"],
    "properties": {
        "event_type": {"type": "string"},
        "aggregate_id": {"type": "string", "format": "uuid"},
        "payload": {"type": "object"},
        "idempotency_key": {"type": "string", "format": "uuid"},
        "correlation_id": {"type": "string", "format": "uuid"},
        "canonical_ids": {"type": "object"}
    }
}

class EventValidator:
    """
    Validates events against canonical schema
    """
    
    @staticmethod
    def validate_event(event_data):
        """Validate event against canonical schema"""
        try:
            validate(instance=event_data, schema=CANONICAL_SCHEMA)
            return {"valid": True, "errors": []}
        except ValidationError as e:
            return {"valid": False, "errors": [str(e)]}
    
    @staticmethod
    def validate_canonical_ids(event_data):
        """Validate canonical IDs are present and valid"""
        required_ids = {
            "ListingCreated": ["listing_id", "plot_id"],
            "DealApproved": ["deal_id", "customer_id", "listing_id"],
            "JournalPosted": ["journal_id"],
            "ReceiptGenerated": ["receipt_id", "deal_id"]
        }
        
        event_type = event_data.get("event_type")
        canonical_ids = event_data.get("canonical_ids", {})
        
        if event_type in required_ids:
            missing = [id for id in required_ids[event_type] if id not in canonical_ids]
            if missing:
                return {"valid": False, "errors": [f"Missing canonical IDs: {missing}"]}
        
        return {"valid": True, "errors": []}
```

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: Integration Layer Team







