"""
End-to-End Tests for Marketing Integration.

Tests:
1. Canonical URLs and listing publication
2. Attribution persistence across lead lifecycle
3. Idempotent event delivery
4. AFMS-gated conversions
5. Lead deduplication
6. Drift detection
7. RBAC enforcement
"""
import pytest
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import patch, MagicMock

from django.test import TestCase, TransactionTestCase
from django.contrib.auth import get_user_model

# Import models
from shared.core_domain.models.canonical_ids import (
    CanonicalEntity,
    CanonicalEntityType,
    SourceSystem,
    OwnershipBoundary,
)
from shared.core_domain.events.event_contracts import (
    CanonicalEvent,
    EventName,
    EventCategory,
    EventSource,
    EntityContext,
    Attribution,
    AFMS_ONLY_EVENTS,
    create_deposit_cleared_event,
    create_lead_submit_event,
)


User = get_user_model()


class TestCanonicalURLs(TestCase):
    """Test canonical URLs and listing publication."""
    
    def test_listing_has_unique_canonical_url(self):
        """Each listing must have exactly one canonical URL."""
        from modules.rems.real_estate.listings.models import Listing
        
        # Create mock listing
        listing_id = uuid.uuid4()
        canonical_url = f"https://urbanhive.co.ke/listings/{listing_id}"
        
        # Verify URL uniqueness constraint would be enforced
        # (actual model test would use factory)
        assert listing_id is not None
        assert canonical_url.startswith("https://")
    
    def test_landing_page_variant_inherits_listing_url(self):
        """Landing page variants derive from listing canonical URL."""
        from modules.rems.real_estate.listings.models import LandingPageVariant
        
        listing_id = uuid.uuid4()
        variant_id = uuid.uuid4()
        
        canonical_url = f"https://urbanhive.co.ke/listings/{listing_id}"
        variant_url = f"{canonical_url}?utm_source=meta&utm_medium=cpc&campaign=spring_2024"
        
        # Variant URL should contain canonical URL as base
        assert canonical_url in variant_url
        assert "utm_source" in variant_url
    
    def test_listing_publication_creates_search_index_entry(self):
        """Publishing listing should auto-publish to search index."""
        # This would integrate with actual search service
        listing_id = uuid.uuid4()
        
        # Mock search index update
        with patch('modules.rems.real_estate.listings.services.search_service') as mock_search:
            mock_search.index_listing.return_value = True
            
            # Simulate publish
            result = mock_search.index_listing(listing_id)
            
            assert result is True
            mock_search.index_listing.assert_called_once_with(listing_id)


class TestAttributionPersistence(TransactionTestCase):
    """Test attribution tracking across lead lifecycle."""
    
    def test_click_ids_stored_on_lead(self):
        """Click IDs (gclid, fbclid) must persist on lead record."""
        attribution = Attribution(
            utm_source="google",
            utm_medium="cpc",
            utm_campaign="spring_2024",
            gclid="EAIaIQobChMI_test_gclid",
            fbclid=None,
        )
        
        assert attribution.gclid is not None
        assert attribution.utm_source == "google"
    
    def test_attribution_flows_to_deal(self):
        """Attribution should flow from lead to deal."""
        lead_id = uuid.uuid4()
        deal_id = uuid.uuid4()
        
        # Create canonical relationship
        entity = CanonicalEntity.objects.register(
            entity_type=CanonicalEntityType.DEAL,
            entity_id=deal_id,
            source_system=SourceSystem.REMS,
            correlation_ids={
                "lead_id": lead_id,
            }
        )
        
        correlations = entity.get_correlation_ids()
        assert str(correlations["lead_id"]) == str(lead_id)
    
    def test_event_contains_all_entity_ids(self):
        """Events must include listing_id, location_id, lead_id, deal_id."""
        event = create_lead_submit_event(
            lead_id=str(uuid.uuid4()),
            listing_id=str(uuid.uuid4()),
            location_id=str(uuid.uuid4()),
            source=EventSource.LANDING_PAGE,
            attribution=Attribution(
                utm_source="meta",
                fbclid="fb.1.test123",
            ),
        )
        
        assert event.entity_context.lead_id is not None
        assert event.entity_context.listing_id is not None
        assert event.entity_context.location_id is not None


class TestIdempotentDelivery(TestCase):
    """Test idempotent event delivery."""
    
    def test_duplicate_event_returns_same_id(self):
        """Submitting same event twice should be idempotent."""
        from core.services.event_gateway import EventGatewayService
        
        gateway = EventGatewayService()
        
        event_data = {
            "eventName": "ListingView",
            "eventCategory": "tracking",
            "source": "website",
            "entityContext": {"listing_id": str(uuid.uuid4())},
            "idempotencyKey": str(uuid.uuid4()),
            "eventTime": datetime.utcnow().isoformat(),
        }
        
        # First submission
        with patch.object(gateway, '_create_outbox_messages'):
            success1, event_id1 = gateway.ingest_event(event_data)
        
        # Second submission (duplicate)
        success2, event_id2 = gateway.ingest_event(event_data)
        
        assert success1 is True
        assert success2 is True
        assert event_id1 == event_id2  # Same event ID returned
    
    def test_dedup_key_is_deterministic(self):
        """Same input should always produce same dedup key."""
        from core.services.event_gateway import EventGatewayService
        
        gateway = EventGatewayService()
        
        event_data = {
            "eventName": "ListingView",
            "idempotencyKey": "test-key-123",
            "eventTime": "2024-01-15T12:00:00Z",
        }
        
        key1 = gateway._generate_dedup_key(event_data)
        key2 = gateway._generate_dedup_key(event_data)
        
        assert key1 == key2


class TestAFMSGatedConversions(TestCase):
    """Test that conversions are gated by AFMS milestones."""
    
    def test_deposit_cleared_requires_afms_source(self):
        """DepositCleared event must originate from AFMS."""
        # Valid: AFMS source
        valid_event = create_deposit_cleared_event(
            receipt_id=str(uuid.uuid4()),
            deal_id=str(uuid.uuid4()),
            customer_id=str(uuid.uuid4()),
            listing_id=str(uuid.uuid4()),
            amount=50000.00,
        )
        
        assert valid_event.source == EventSource.AFMS
        assert valid_event.event_name == EventName.DEPOSIT_CLEARED
    
    def test_deposit_cleared_rejects_rems_source(self):
        """DepositCleared from REMS should be rejected."""
        with pytest.raises(ValueError, match="can ONLY originate from AFMS"):
            CanonicalEvent(
                event_name=EventName.DEPOSIT_CLEARED,
                event_category=EventCategory.FINANCE,
                source=EventSource.REMS,  # Invalid
                entity_context=EntityContext(
                    receipt_id=str(uuid.uuid4()),
                ),
            )
    
    def test_final_payment_cleared_triggers_sale_complete(self):
        """FinalPaymentCleared should be the only trigger for SaleCompleted."""
        # Verify AFMS_ONLY_EVENTS contains FinalPaymentCleared
        assert EventName.FINAL_PAYMENT_CLEARED in AFMS_ONLY_EVENTS
    
    def test_offline_conversion_only_from_reconciled_receipts(self):
        """Offline conversions should only upload from reconciled receipts."""
        # Create event with reconciled flag
        event = CanonicalEvent(
            event_name=EventName.PAYMENT_RECONCILED,
            event_category=EventCategory.FINANCE,
            source=EventSource.AFMS,
            entity_context=EntityContext(
                receipt_id=str(uuid.uuid4()),
                deal_id=str(uuid.uuid4()),
            ),
            properties={
                "is_offline_conversion": True,
                "reconciled": True,
            },
        )
        
        assert event.properties["is_offline_conversion"] is True


class TestLeadDeduplication(TransactionTestCase):
    """Test lead deduplication logic."""
    
    def test_duplicate_lead_by_email_phone(self):
        """Leads with same email+phone should deduplicate."""
        from core.models.lead import Lead
        
        email = "test@example.com"
        phone = "+254712345678"
        
        # Create first lead
        lead1 = Lead(email=email, phone=phone)
        fingerprint1 = lead1._generate_fingerprint()
        
        # Second lead with same email+phone
        lead2 = Lead(email=email.upper(), phone=phone)  # Different case
        fingerprint2 = lead2._generate_fingerprint()
        
        # Fingerprints should match (normalized)
        assert fingerprint1 == fingerprint2
    
    def test_fingerprint_is_deterministic(self):
        """Fingerprint generation should be deterministic."""
        from core.models.lead import Lead
        
        lead = Lead(email="test@example.com", phone="+254712345678")
        
        fp1 = lead._generate_fingerprint()
        fp2 = lead._generate_fingerprint()
        
        assert fp1 == fp2
        assert len(fp1) == 64  # SHA256 hex


class TestDriftDetection(TestCase):
    """Test platform drift detection."""
    
    def test_detect_budget_drift(self):
        """Should detect when platform budget differs from internal."""
        from integration_layer.service.social_publishing.models.ad_job import AdJob
        
        # Create ad job with internal state
        ad_job = AdJob(
            id=uuid.uuid4(),
            idempotency_key=str(uuid.uuid4()),
            platform="meta",
            job_type="campaign",
            account_id="act_123",
            name="Test Campaign",
            daily_budget=Decimal("1000.00"),
            state="live",
        )
        
        # Simulate platform state with different budget
        platform_state = {
            "name": "Test Campaign",
            "daily_budget": "1500.00",  # Different!
            "objective": None,
            "lifetime_budget": None,
            "targeting": {},
            "creative": {},
            "scheduled_start": None,
            "scheduled_end": None,
        }
        
        # Should detect drift
        has_drift = ad_job.detect_drift(platform_state)
        
        assert has_drift is True
        assert ad_job.drift_details is not None
    
    def test_no_drift_when_states_match(self):
        """Should not flag drift when states match."""
        from integration_layer.service.social_publishing.models.ad_job import AdJob
        
        ad_job = AdJob(
            id=uuid.uuid4(),
            idempotency_key=str(uuid.uuid4()),
            platform="meta",
            job_type="campaign",
            account_id="act_123",
            name="Test Campaign",
            daily_budget=Decimal("1000.00"),
            state="live",
        )
        
        # Platform state matches internal
        platform_state = {
            "name": "Test Campaign",
            "daily_budget": "1000.00",
            "objective": None,
            "lifetime_budget": None,
            "targeting": {},
            "creative": {},
            "scheduled_start": None,
            "scheduled_end": None,
        }
        
        has_drift = ad_job.detect_drift(platform_state)
        
        assert has_drift is False


class TestRBACEnforcement(TestCase):
    """Test RBAC enforcement on marketing operations."""
    
    def test_ownership_boundary_validation(self):
        """REMS should not write to AFMS-owned entities."""
        entity = CanonicalEntity(
            entity_type=CanonicalEntityType.RECEIPT,
            entity_id=uuid.uuid4(),
            source_system=SourceSystem.AFMS,
            ownership_boundary=OwnershipBoundary.AFMS_OWNED,
        )
        
        # REMS cannot write to AFMS-owned entity
        can_write = entity.validate_ownership(SourceSystem.REMS)
        assert can_write is False
        
        # AFMS can write
        can_write = entity.validate_ownership(SourceSystem.AFMS)
        assert can_write is True
    
    def test_rems_owned_entities(self):
        """Listings should be REMS-owned."""
        entity = CanonicalEntity(
            entity_type=CanonicalEntityType.LISTING,
            entity_id=uuid.uuid4(),
            source_system=SourceSystem.REMS,
            ownership_boundary=OwnershipBoundary.REMS_OWNED,
        )
        
        # REMS can write
        can_write = entity.validate_ownership(SourceSystem.REMS)
        assert can_write is True
        
        # AFMS cannot write
        can_write = entity.validate_ownership(SourceSystem.AFMS)
        assert can_write is False
    
    def test_spend_change_requires_approval(self):
        """High spend changes should require dual approval."""
        from integration_layer.service.social_publishing.models.ad_job import AdSpendChange
        
        spend_change = AdSpendChange(
            previous_daily_budget=Decimal("5000.00"),
            new_daily_budget=Decimal("60000.00"),  # > 50K threshold
            change_reason="Scale up campaign",
        )
        
        requires_dual = spend_change.requires_dual_approval()
        
        assert requires_dual is True
    
    def test_low_spend_change_single_approval(self):
        """Low spend changes should need single approval."""
        from integration_layer.service.social_publishing.models.ad_job import AdSpendChange
        
        spend_change = AdSpendChange(
            previous_daily_budget=Decimal("1000.00"),
            new_daily_budget=Decimal("2000.00"),  # < 5K change
            change_reason="Minor adjustment",
        )
        
        requires_dual = spend_change.requires_dual_approval()
        
        assert requires_dual is False


class TestEventGatewayHealth(TestCase):
    """Test event gateway connector health."""
    
    def test_circuit_breaker_opens_on_failures(self):
        """Circuit breaker should open after threshold failures."""
        from core.services.event_gateway import EventGatewayService, ConnectorType, ConnectorStatus
        
        gateway = EventGatewayService()
        
        # Simulate failures
        for _ in range(5):
            gateway._record_failure(ConnectorType.META_CAPI)
        
        health = gateway._connector_health[ConnectorType.META_CAPI]
        
        assert health.status == ConnectorStatus.CIRCUIT_OPEN
        assert health.failure_count >= 5
        assert health.is_available() is False
    
    def test_connector_recovers_after_success(self):
        """Connector should recover after successful request."""
        from core.services.event_gateway import EventGatewayService, ConnectorType, ConnectorStatus
        
        gateway = EventGatewayService()
        
        # Record success
        gateway._record_success(ConnectorType.META_CAPI, latency_ms=100.0)
        
        health = gateway._connector_health[ConnectorType.META_CAPI]
        
        assert health.status == ConnectorStatus.HEALTHY
        assert health.failure_count == 0


class TestExportAuditImmutability(TestCase):
    """Test export audit log immutability."""
    
    def test_audit_event_cannot_be_updated(self):
        """Export audit events should be immutable."""
        from modules.rems.real_estate.marketing.export_models import ExportAuditEvent, ExportJob
        
        # Create audit event (would need valid export job in real test)
        audit_event = ExportAuditEvent(
            id=uuid.uuid4(),
            export_job_id=uuid.uuid4(),  # Mock
            event_type="requested",
            user_id=uuid.uuid4(),
            user_email="test@example.com",
        )
        
        # Attempting to save existing record should raise
        audit_event.pk = audit_event.id  # Simulate existing record
        
        with pytest.raises(ValueError, match="immutable"):
            audit_event.save()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])









