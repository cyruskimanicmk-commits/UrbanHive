"""Payment plan catalog and deal schedules."""

import uuid
from decimal import Decimal
from django.db import models
from django.utils import timezone

from finance.models.base import BaseModel, ImmutableModel


class ProjectPaymentPolicy(ImmutableModel):
    """Versioned, immutable project payment policy owned by Finance."""

    STATUS_CHOICES = [
        ("DRAFT", "Draft"),
        ("EFFECTIVE", "Effective"),
        ("RETIRED", "Retired"),
        ("SUPERSEDED", "Superseded"),
    ]

    project_id = models.UUIDField(db_index=True, help_text="Project ID from core.project")
    version = models.IntegerField(help_text="Monotonic version per project")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="DRAFT", db_index=True)
    effective_at = models.DateTimeField(null=True, blank=True)
    superseded_at = models.DateTimeField(null=True, blank=True)

    deposit_rules = models.JSONField(default=dict, blank=True)
    tenor_rules = models.JSONField(default=list, blank=True)
    late_fee_policy = models.JSONField(default=dict, blank=True)
    discount_policy = models.JSONField(default=dict, blank=True)
    grace_period_days = models.IntegerField(default=0)
    allowed_channels = models.JSONField(default=list, blank=True)
    milestone_thresholds = models.JSONField(default=dict, blank=True)
    reschedule_policy = models.JSONField(default=dict, blank=True)
    termination_policy = models.JSONField(default=dict, blank=True)
    calculator_schema = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "finance_project_payment_policy"
        unique_together = [["project_id", "version"]]
        indexes = [
            models.Index(fields=["project_id", "status"]),
        ]

    def __str__(self):
        return f"Policy v{self.version} for project {self.project_id}"


class PaymentPlanTemplate(BaseModel):
    """Plan templates under a project policy."""

    VISIBILITY_CHOICES = [
        ("PUBLIC", "Public"),
        ("INTERNAL", "Internal"),
    ]

    policy = models.ForeignKey(
        ProjectPaymentPolicy, on_delete=models.PROTECT, related_name="plan_templates"
    )
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    tenor_months = models.IntegerField()
    frequency = models.CharField(max_length=20, default="MONTHLY")
    deposit_pct = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    installment_structure = models.CharField(max_length=50, default="FLAT")
    charges = models.JSONField(default=dict, blank=True)
    visibility = models.CharField(max_length=20, choices=VISIBILITY_CHOICES, default="INTERNAL")
    is_customizable = models.BooleanField(default=False)
    customizable_fields = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "finance_payment_plan_template"
        indexes = [
            models.Index(fields=["policy", "visibility"]),
        ]

    def __str__(self):
        return f"{self.name} (v{self.policy.version})"


class Deal(BaseModel):
    """Deal bound to a project policy version and selected template."""

    STATUS_CHOICES = [
        ("PROPOSAL", "Proposal"),
        ("ACTIVE", "Active"),
        ("ARREARS", "Arrears"),
        ("TERMINATED", "Terminated"),
        ("COMPLETED", "Completed"),
        ("RESCHEDULED", "Rescheduled"),
    ]

    reservation_id = models.UUIDField(db_index=True, help_text="Reservation/booking id")
    project_id = models.UUIDField(db_index=True)
    customer_id = models.UUIDField(db_index=True)
    listing_id = models.UUIDField(
        null=True,
        blank=True,
        db_index=True,
        help_text="ListingId from canonical registry",
    )
    plot_id = models.UUIDField(
        null=True,
        blank=True,
        db_index=True,
        help_text="PlotId from canonical registry",
    )
    policy = models.ForeignKey(
        ProjectPaymentPolicy, on_delete=models.PROTECT, related_name="deals"
    )
    plan_template = models.ForeignKey(
        PaymentPlanTemplate, on_delete=models.PROTECT, related_name="deals", null=True, blank=True
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PROPOSAL", db_index=True)
    total_amount = models.DecimalField(max_digits=19, decimal_places=4)
    currency = models.CharField(max_length=3, default="KES")
    locked_price_reference = models.CharField(max_length=100, blank=True)
    county = models.CharField(max_length=100, blank=True)
    project_name = models.CharField(max_length=200, blank=True)
    assigned_agent_id = models.UUIDField(null=True, blank=True, db_index=True)

    class Meta:
        db_table = "finance_deal"
        indexes = [
            models.Index(fields=["project_id", "status"]),
            models.Index(fields=["assigned_agent_id"]),
        ]

    def __str__(self):
        return f"Deal {self.id} ({self.status})"


class DealPaymentSchedule(BaseModel):
    """Versioned schedule per deal."""

    STATUS_CHOICES = [
        ("ACTIVE", "Active"),
        ("SUPERSEDED", "Superseded"),
        ("TERMINATED", "Terminated"),
    ]

    deal = models.ForeignKey(Deal, on_delete=models.CASCADE, related_name="schedules")
    schedule_version = models.IntegerField(default=1)
    supersedes = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="superseded_by"
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="ACTIVE", db_index=True)
    activation_event_id = models.UUIDField(null=True, blank=True)

    class Meta:
        db_table = "finance_deal_payment_schedule"
        unique_together = [["deal", "schedule_version"]]
        indexes = [
            models.Index(fields=["deal", "status"]),
        ]

    def __str__(self):
        return f"Schedule v{self.schedule_version} for deal {self.deal_id}"


class DealPaymentScheduleLine(BaseModel):
    """Individual schedule line with reconciliation-friendly reference."""

    STATUS_CHOICES = [
        ("DUE", "Due"),
        ("PAID", "Paid"),
        ("PARTIAL", "Partial"),
        ("WAIVED", "Waived"),
        ("DISPUTED", "Disputed"),
        ("REVERSED", "Reversed"),
        ("CANCELLED", "Cancelled"),
    ]

    ITEM_TYPES = [
        ("DEPOSIT", "Deposit"),
        ("INSTALLMENT", "Installment"),
        ("FINAL", "Final Payment"),
        ("PENALTY", "Penalty"),
        ("ADJUSTMENT", "Adjustment"),
        ("CREDIT_NOTE", "Credit Note"),
    ]

    schedule = models.ForeignKey(
        DealPaymentSchedule, on_delete=models.CASCADE, related_name="lines"
    )
    line_ref = models.CharField(max_length=64, unique=True, db_index=True)
    due_date = models.DateField()
    amount = models.DecimalField(max_digits=19, decimal_places=4)
    currency = models.CharField(max_length=3, default="KES")
    allocation = models.JSONField(default=dict, blank=True)
    item_type = models.CharField(max_length=20, choices=ITEM_TYPES, default="INSTALLMENT")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="DUE", db_index=True)
    paid_amount = models.DecimalField(max_digits=19, decimal_places=4, default=Decimal("0.0000"))
    waived_amount = models.DecimalField(max_digits=19, decimal_places=4, default=Decimal("0.0000"))
    disputed_reason_code = models.CharField(max_length=50, blank=True)
    channel_hint = models.CharField(max_length=20, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    payment_reference = models.CharField(
        max_length=120,
        blank=True,
        db_index=True,
        help_text="Universal payment reference tied to this schedule line.",
    )
    reference_checksum = models.CharField(
        max_length=12,
        blank=True,
        help_text="Checksum for truncated reference validation.",
    )
    policy_version = models.CharField(
        max_length=20,
        blank=True,
        help_text="Posting/matching policy version at creation time.",
    )

    class Meta:
        db_table = "finance_deal_payment_schedule_line"
        indexes = [
            models.Index(fields=["due_date", "status"]),
            models.Index(fields=["payment_reference"]),
        ]

    def __str__(self):
        return f"{self.line_ref} ({self.status})"


class DealProposal(BaseModel):
    """Website-captured proposal awaiting desktop/finance processing."""

    STATUS_CHOICES = [
        ("SUBMITTED", "Submitted"),
        ("UNDER_REVIEW", "Under Review"),
        ("ACCEPTED", "Accepted"),
        ("REJECTED", "Rejected"),
    ]

    project_id = models.UUIDField(db_index=True)
    customer_id = models.UUIDField(db_index=True)
    plot_id = models.UUIDField(null=True, blank=True, db_index=True)
    selected_template = models.ForeignKey(
        PaymentPlanTemplate, on_delete=models.SET_NULL, null=True, blank=True
    )
    intent_amount = models.DecimalField(max_digits=19, decimal_places=4, default=Decimal("0.0000"))
    preferred_channel = models.CharField(max_length=20, blank=True)
    calculator_snapshot = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="SUBMITTED", db_index=True)
    routed_to = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = "finance_deal_proposal"
        indexes = [
            models.Index(fields=["project_id", "status"]),
        ]

    def __str__(self):
        return f"Proposal {self.id} ({self.status})"


class ArrearsStatus(BaseModel):
    """Arrears tracker per deal/schedule."""

    STATUS_CHOICES = [
        ("HEALTHY", "Healthy"),
        ("WARNING", "Warning"),
        ("ARREARS", "Arrears"),
        ("BLOCKED", "Blocked"),
    ]

    deal = models.ForeignKey(Deal, on_delete=models.CASCADE, related_name="arrears_states")
    schedule = models.ForeignKey(
        DealPaymentSchedule, on_delete=models.CASCADE, related_name="arrears_states"
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="HEALTHY", db_index=True)
    triggered_line = models.ForeignKey(
        DealPaymentScheduleLine, on_delete=models.SET_NULL, null=True, blank=True
    )
    grace_applied_until = models.DateField(null=True, blank=True)
    blocked_at = models.DateTimeField(null=True, blank=True)
    auto_cleared_at = models.DateTimeField(null=True, blank=True)
    manual_override_request_id = models.UUIDField(null=True, blank=True)

    class Meta:
        db_table = "finance_arrears_status"
        indexes = [
            models.Index(fields=["deal", "status"]),
        ]

    def __str__(self):
        return f"Arrears {self.status} for deal {self.deal_id}"


class PaymentReminder(BaseModel):
    """Reminder events per schedule line."""

    REMINDER_TYPES = [
        ("PRE_DUE", "Pre Due"),
        ("DUE", "Due Date"),
        ("POST_DUE", "Post Due"),
    ]

    deal = models.ForeignKey(Deal, on_delete=models.CASCADE, related_name="payment_reminders")
    schedule_line = models.ForeignKey(
        DealPaymentScheduleLine, on_delete=models.CASCADE, related_name="reminders"
    )
    reminder_type = models.CharField(max_length=20, choices=REMINDER_TYPES)
    sent_at = models.DateTimeField(default=timezone.now)
    channel = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=20, default="SENT")

    class Meta:
        db_table = "finance_payment_reminder"
        indexes = [
            models.Index(fields=["reminder_type", "sent_at"]),
        ]

    def __str__(self):
        return f"{self.reminder_type} for {self.schedule_line_id}"


class RescheduleEvent(BaseModel):
    """Reschedule event that replaces remaining schedule lines."""

    deal = models.ForeignKey(Deal, on_delete=models.CASCADE, related_name="reschedule_events")
    old_schedule = models.ForeignKey(
        DealPaymentSchedule, on_delete=models.PROTECT, related_name="reschedule_from"
    )
    new_schedule = models.ForeignKey(
        DealPaymentSchedule, on_delete=models.PROTECT, related_name="reschedule_to"
    )
    reason_code = models.CharField(max_length=50, blank=True)
    approval_request_id = models.UUIDField(null=True, blank=True)

    class Meta:
        db_table = "finance_reschedule_event"

    def __str__(self):
        return f"Reschedule {self.id} for deal {self.deal_id}"


class TerminationEvent(BaseModel):
    """Termination workflow outcomes."""

    deal = models.ForeignKey(Deal, on_delete=models.CASCADE, related_name="termination_events")
    reason_code = models.CharField(max_length=50)
    refund_amount = models.DecimalField(max_digits=19, decimal_places=4, default=Decimal("0.0000"))
    penalty_amount = models.DecimalField(max_digits=19, decimal_places=4, default=Decimal("0.0000"))
    commission_clawback = models.DecimalField(max_digits=19, decimal_places=4, default=Decimal("0.0000"))
    journals_batch_id = models.UUIDField(null=True, blank=True)
    approval_request_id = models.UUIDField(null=True, blank=True)
    inventory_release_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "finance_termination_event"

    def __str__(self):
        return f"Termination {self.id} for deal {self.deal_id}"
