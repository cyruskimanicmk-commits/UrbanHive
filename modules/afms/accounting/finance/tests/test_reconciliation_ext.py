import pytest
from decimal import Decimal
from django.utils import timezone
from django.contrib.auth import get_user_model

from finance.services.reconciliation_ext_service import (
    IngestionService,
    MatchingEngine,
    ReconciliationRunService,
    PostingIntegrity,
)
from finance.models import (
    InboundTransaction,
    MatchingRuleSet,
    ReconciliationRun,
    ReconciliationMatch,
)
from finance.models import Receipt, Journal

User = get_user_model()


@pytest.fixture
def user2(db):
    return User.objects.create_user(username="approver2", password="pass")


@pytest.fixture
def project_segment(db):
    from finance.models import ProjectSegment
    return ProjectSegment.objects.create(code="PRJ1", name="Project 1")


@pytest.fixture
def receipt(db, user, project_segment):
    return Receipt.objects.create(
        receipt_date=timezone.now().date(),
        customer_id="cust-1",
        customer_name="Test Customer",
        payment_method="MPESA",
        payment_reference="REF123",
        amount=Decimal("1000.00"),
        status="POSTED",
        created_by=user,
    )


@pytest.fixture
def journal(db, user):
    return Journal.objects.create(
        journal_number="JNL-TEST",
        journal_date=timezone.now().date(),
        journal_type=None,
        posting_profile=None,
        source_module="FINANCE",
        description="Test",
        status="POSTED",
        created_by=user,
    )


@pytest.mark.django_db
def test_ingestion_idempotent(user, mpesa_account):
    payload = {
        "source_id": "ABC123",
        "amount": "1000.00",
        "currency": "KES",
        "payer_phone": "+254700000000",
        "transaction_date": timezone.now(),
        "idempotency_key": "idem-1",
    }
    tx1 = IngestionService.ingest(
        source_type="MPESA_WEBHOOK",
        source_id="ABC123",
        payload=payload,
        connector_version="v1",
        processor_version="v1",
        idempotency_key="idem-1",
    )
    tx2 = IngestionService.ingest(
        source_type="MPESA_WEBHOOK",
        source_id="ABC123",
        payload=payload,
        connector_version="v1",
        processor_version="v1",
        idempotency_key="idem-1",
    )
    assert tx1.id == tx2.id
    assert InboundTransaction.objects.count() == 1


@pytest.mark.django_db
def test_matching_engine_threshold(user, project_segment, receipt):
    rules = MatchingRuleSet.objects.create(
        project=project_segment,
        amount_tolerance=Decimal("50.00"),
        timing_window_days=3,
        phone_weight=Decimal("0.35"),
        amount_weight=Decimal("0.45"),
        reference_weight=Decimal("0.20"),
        auto_match_threshold=Decimal("0.50"),
    )
    inbound = InboundTransaction.objects.create(
        source_type="MPESA_WEBHOOK",
        source_id="XYZ1",
        transaction_date=timezone.now(),
        amount=receipt.amount,
        currency="KES",
        payer_phone=receipt.customer_id or "",
        reference=receipt.payment_reference,
        raw_payload={},
        payload_hash="hash",
        connector_version="v1",
        processor_version="v1",
        ingestion_method="WEBHOOK",
        idempotency_key="idem-match",
    )
    run = ReconciliationRun.objects.create(project=project_segment, started_by=user)
    match = MatchingEngine.auto_match(inbound, rules, run)
    assert match is not None
    assert match.method == "AUTO"
    assert inbound.status == "MATCHED"
    assert run.auto_match_count == 1


@pytest.mark.django_db
def test_dual_control_prevents_same_approver(user, user2, project_segment):
    run = ReconciliationRunService.start(project_segment, None, None, user=user)
    run = ReconciliationRunService.submit_for_review(run, notes="review", user=user2)
    with pytest.raises(Exception):
        ReconciliationRunService.approve(run, user=user2)


@pytest.mark.django_db
def test_posting_integrity_blocks_double_post(user, project_segment, receipt, journal):
    run = ReconciliationRun.objects.create(project=project_segment, started_by=user)
    match = ReconciliationMatch.objects.create(
        inbound=None,
        receipt=receipt,
        run=run,
        method="MANUAL",
        confidence=Decimal("0.0"),
        allocated_amount=receipt.amount,
        allocation_detail={},
        requires_dual_control=False,
        created_by=user,
    )
    PostingIntegrity.link_journal(match, journal)
    with pytest.raises(Exception):
        PostingIntegrity.link_journal(match, journal)
