"""Service layer for payment plan catalog, schedules, arrears, and reconciliation hooks."""

import uuid
from datetime import date, timedelta
from decimal import Decimal
from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from finance.models import (
    ProjectPaymentPolicy,
    PaymentPlanTemplate,
    Deal,
    DealPaymentSchedule,
    DealPaymentScheduleLine,
    ArrearsStatus,
)
from finance.services.canonical_registry_client import CanonicalRegistryClient


class PaymentPlanService:
    """High-level operations for payment plans and deals."""

    @staticmethod
    def generate_schedule_from_template(deal: Deal, template: PaymentPlanTemplate, start_date: date):
        """
        Generate a deal payment schedule from a template.

        - Locks to policy version on the deal.
        - Creates deposit + installments according to template tenor and deposit pct.
        - Returns the created schedule.
        """
        CanonicalRegistryClient.ensure_valid_deal_context(deal)

        with transaction.atomic():
            schedule_version = (deal.schedules.aggregate(max_ver=Max("schedule_version")).get("max_ver") or 0) + 1
            schedule = DealPaymentSchedule.objects.create(
                deal=deal,
                schedule_version=schedule_version,
            )

            total = deal.total_amount
            deposit_amount = (total * template.deposit_pct / Decimal("100")).quantize(Decimal("0.0001"))
            remaining = total - deposit_amount
            monthly_amount = (remaining / template.tenor_months).quantize(Decimal("0.0001"))

            # Deposit line
            PaymentPlanService._create_line(
                schedule=schedule,
                due_date=start_date,
                amount=deposit_amount,
                item_type="DEPOSIT",
            )

            # Installments
            for i in range(template.tenor_months):
                due = start_date + timedelta(days=30 * (i + 1))
                PaymentPlanService._create_line(
                    schedule=schedule,
                    due_date=due,
                    amount=monthly_amount,
                    item_type="INSTALLMENT",
                )

            return schedule

    @staticmethod
    def _create_line(schedule: DealPaymentSchedule, due_date: date, amount: Decimal, item_type: str):
        """Create a schedule line with unique reference."""
        line_ref = f"DL-{uuid.uuid4().hex[:10].upper()}"
        return DealPaymentScheduleLine.objects.create(
            schedule=schedule,
            line_ref=line_ref,
            due_date=due_date,
            amount=amount,
            allocation={"principal": amount, "fees": Decimal("0.00"), "penalties": Decimal("0.00")},
            item_type=item_type,
        )

    @staticmethod
    def evaluate_arrears(schedule: DealPaymentSchedule, grace_days: int = 0):
        """
        Evaluate arrears for a schedule:
        - Applies grace period.
        - Flags oldest overdue line and sets arrears status on deal.
        """
        today = timezone.now().date()
        overdue_lines = schedule.lines.filter(status__in=["DUE", "PARTIAL"], due_date__lt=today - timedelta(days=grace_days)).order_by("due_date")
        if not overdue_lines.exists():
            return PaymentPlanService._set_arrears_status(schedule, "HEALTHY", None, None)

        triggered = overdue_lines.first()
        blocked_at = timezone.now()
        return PaymentPlanService._set_arrears_status(
            schedule,
            status="ARREARS",
            triggered_line=triggered,
            blocked_at=blocked_at,
        )

    @staticmethod
    def _set_arrears_status(schedule: DealPaymentSchedule, status: str, triggered_line=None, blocked_at=None):
        """Create or update arrears status record."""
        obj, _ = ArrearsStatus.objects.update_or_create(
            deal=schedule.deal,
            schedule=schedule,
            defaults={
                "status": status,
                "triggered_line": triggered_line,
                "blocked_at": blocked_at,
            },
        )
        return obj

    @staticmethod
    def apply_receipt_to_line(
        line: DealPaymentScheduleLine,
        amount: Decimal,
        receipt=None,
        applied_by=None,
    ):
        """
        Apply a payment amount to a schedule line, handling partial/paid status.
        Uses LINE_AMOUNT_TOLERANCE for payment matching.
        """
        from finance.models import ReceiptApplication
        from finance.constants import RECONCILIATION_TOLERANCES

        new_paid = line.paid_amount + amount
        line.paid_amount = new_paid
        # Use tolerance when checking if line is fully paid
        tolerance = Decimal(str(RECONCILIATION_TOLERANCES['LINE_AMOUNT_TOLERANCE']))
        if new_paid >= (line.amount - tolerance):
            line.status = "PAID"
        else:
            line.status = "PARTIAL"
        line.save(update_fields=["paid_amount", "status", "updated_at"])

        # Persist application (idempotent-ish per unique_together)
        if receipt:
            ReceiptApplication.objects.update_or_create(
                receipt=receipt,
                schedule_line=line,
                defaults={"applied_amount": amount, "applied_by": applied_by},
            )

        PaymentPlanService._emit_line_event(line)
        return line

    @staticmethod
    def _emit_line_event(line: DealPaymentScheduleLine):
        """Emit outbox events for schedule and milestone clears."""
        from integration_layer.core.services.outbox import enqueue_outbox

        schedule = line.schedule
        deal = schedule.deal
        aggregate_id = str(deal.id)
        enqueue_outbox(
            event_type="ScheduleActivated",
            aggregate_id=aggregate_id,
            payload={
                "deal_id": str(deal.id),
                "schedule_version": schedule.schedule_version,
                "line_ref": line.line_ref,
                "item_type": line.item_type,
                "status": line.status,
            },
        )

        if line.status != "PAID":
            return

        if line.item_type == "DEPOSIT":
            enqueue_outbox(
                event_type="ClearedDeposit",
                aggregate_id=aggregate_id,
                payload={
                    "deal_id": str(deal.id),
                    "line_ref": line.line_ref,
                    "amount": str(line.amount),
                },
            )
            enqueue_outbox(
                event_type="ClearedDepositConfirmed",
                aggregate_id=aggregate_id,
                payload={
                    "deal_id": str(deal.id),
                    "line_ref": line.line_ref,
                    "amount": str(line.amount),
                },
            )

        # Threshold clearance (basic check using milestone_thresholds on policy if available)
        policy = getattr(deal, "policy", None)
        threshold_pct = None
        if policy and policy.milestone_thresholds:
            threshold_pct = policy.milestone_thresholds.get("threshold_pct")
        total_paid = sum(l.paid_amount for l in schedule.lines.all())
        if threshold_pct:
            threshold_amount = (deal.total_amount * Decimal(str(threshold_pct)) / Decimal("100")).quantize(
                Decimal("0.0001")
            )
            if total_paid >= threshold_amount:
                enqueue_outbox(
                    event_type="ClearedThreshold",
                    aggregate_id=aggregate_id,
                    payload={
                        "deal_id": str(deal.id),
                        "threshold_pct": threshold_pct,
                        "paid_amount": str(total_paid),
                    },
                )

        # Final clearance
        all_paid = schedule.lines.filter(status="PAID").count() == schedule.lines.count()
        if all_paid:
            enqueue_outbox(
                event_type="ClearedFinal",
                aggregate_id=aggregate_id,
                payload={
                    "deal_id": str(deal.id),
                    "total_paid": str(total_paid),
                    "schedule_version": schedule.schedule_version,
                },
            )
            enqueue_outbox(
                event_type="ClearedFinalPaymentConfirmed",
                aggregate_id=aggregate_id,
                payload={
                    "deal_id": str(deal.id),
                    "total_paid": str(total_paid),
                    "schedule_version": schedule.schedule_version,
                },
            )
