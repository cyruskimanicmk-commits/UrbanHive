"""Journal engine models for double-entry bookkeeping."""

from decimal import Decimal
from django.db import models, transaction
from django.db.models import Q
from django.core.exceptions import ValidationError
from django.utils import timezone
from .base import ImmutableModel, SyncableModel, ApprovalRequiredMixin
from .chart_of_accounts import Account, Dimension
from finance.constants import (
    JournalStatus,
    JournalType as JournalTypeEnum,
    SourceModule,
    POSTING_TOLERANCE,
)


class JournalType(models.Model):
    """Journal types configuration."""
    
    code = models.CharField(
        max_length=50,
        unique=True,
        choices=[
            (JournalTypeEnum.SALE, 'Sale'),
            (JournalTypeEnum.RECEIPT, 'Receipt'),
            (JournalTypeEnum.PAYMENT, 'Payment'),
            (JournalTypeEnum.REFUND, 'Refund'),
            (JournalTypeEnum.CREDIT_NOTE, 'Credit Note'),
            (JournalTypeEnum.DEPOSIT, 'Deposit'),
            (JournalTypeEnum.ADJUSTMENT, 'Adjustment'),
            (JournalTypeEnum.ACCRUAL, 'Accrual'),
            (JournalTypeEnum.REVERSAL, 'Reversal'),
            (JournalTypeEnum.CLOSING, 'Closing'),
            (JournalTypeEnum.OPENING, 'Opening'),
        ],
        help_text="Journal type code"
    )
    name = models.CharField(
        max_length=100,
        help_text="Journal type name"
    )
    description = models.TextField(
        blank=True,
        help_text="Description of this journal type"
    )
    requires_approval = models.BooleanField(
        default=False,
        help_text="Whether this journal type requires approval before posting"
    )
    default_posting_profile = models.ForeignKey(
        'PostingProfile',
        on_delete=models.PROTECT,
        related_name='journal_types',
        null=True,
        blank=True,
        help_text="Default posting profile for this journal type"
    )
    
    class Meta:
        db_table = 'finance_journal_type'
        verbose_name = 'Journal Type'
        verbose_name_plural = 'Journal Types'
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class PostingProfile(models.Model):
    """Posting profiles define account mapping rules."""
    
    code = models.CharField(
        max_length=50,
        unique=True,
        help_text="Posting profile code"
    )
    name = models.CharField(
        max_length=200,
        help_text="Posting profile name"
    )
    transaction_type = models.CharField(
        max_length=50,
        help_text="Type of transaction this profile handles"
    )
    description = models.TextField(
        blank=True,
        help_text="Profile description"
    )
    
    # Account mapping rules (stored as JSON)
    debit_account_rule = models.JSONField(
        default=dict,
        help_text="Rules for determining debit account"
    )
    credit_account_rule = models.JSONField(
        default=dict,
        help_text="Rules for determining credit account"
    )
    dimension_rules = models.JSONField(
        default=dict,
        help_text="Rules for required dimensions"
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this profile is active"
    )
    
    class Meta:
        db_table = 'finance_posting_profile'
        verbose_name = 'Posting Profile'
        verbose_name_plural = 'Posting Profiles'
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class ReasonCode(models.Model):
    """Reason codes for journals requiring explanation."""
    
    code = models.CharField(
        max_length=50,
        unique=True,
        help_text="Reason code"
    )
    description = models.TextField(
        help_text="Reason description"
    )
    category = models.CharField(
        max_length=50,
        choices=[
            ('DISCOUNT', 'Discount'),
            ('WRITEOFF', 'Write-off'),
            ('CORRECTION', 'Correction'),
            ('WAIVER', 'Waiver'),
            ('REFUND', 'Refund'),
            ('ADJUSTMENT', 'Adjustment'),
            ('OTHER', 'Other'),
        ],
        help_text="Reason category"
    )
    requires_approval = models.BooleanField(
        default=True,
        help_text="Whether this reason requires approval"
    )
    approval_hierarchy = models.JSONField(
        default=list,
        blank=True,
        help_text="Approval hierarchy for this reason"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this reason code is active"
    )
    
    class Meta:
        db_table = 'finance_reason_code'
        verbose_name = 'Reason Code'
        verbose_name_plural = 'Reason Codes'
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} - {self.description}"


class Journal(ImmutableModel, SyncableModel, ApprovalRequiredMixin):
    """
    Journal header for double-entry bookkeeping.
    
    Immutable after posting - use reversals or adjusting entries.
    """
    
    journal_number = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Journal number (auto-generated)"
    )
    journal_date = models.DateField(
        db_index=True,
        help_text="Journal date"
    )
    journal_type = models.ForeignKey(
        JournalType,
        on_delete=models.PROTECT,
        related_name='journals',
        help_text="Journal type"
    )
    posting_profile = models.ForeignKey(
        PostingProfile,
        on_delete=models.PROTECT,
        related_name='journals',
        null=True,
        blank=True,
        help_text="Posting profile used"
    )
    
    # Source tracking
    source_module = models.CharField(
        max_length=50,
        choices=[
            (SourceModule.SALES, 'Sales'),
            (SourceModule.CRM, 'CRM'),
            (SourceModule.INVENTORY, 'Inventory'),
            (SourceModule.PROCUREMENT, 'Procurement'),
            (SourceModule.PAYROLL, 'Payroll'),
            (SourceModule.FINANCE, 'Finance'),
            (SourceModule.MANUAL, 'Manual'),
        ],
        default=SourceModule.MANUAL,
        help_text="Source module that created this journal"
    )
    source_document_id = models.UUIDField(
        null=True,
        blank=True,
        db_index=True,
        help_text="ID of source document"
    )
    source_document_type = models.CharField(
        max_length=100,
        blank=True,
        help_text="Type of source document"
    )
    
    # Description and reason
    description = models.TextField(
        help_text="Journal description"
    )
    reason_code = models.ForeignKey(
        ReasonCode,
        on_delete=models.PROTECT,
        related_name='journals',
        null=True,
        blank=True,
        help_text="Reason code (required for certain types)"
    )
    
    # Status and posting
    status = models.CharField(
        max_length=20,
        choices=[
            (JournalStatus.DRAFT, 'Draft'),
            (JournalStatus.PENDING_APPROVAL, 'Pending Approval'),
            (JournalStatus.APPROVED, 'Approved'),
            (JournalStatus.POSTED, 'Posted'),
            (JournalStatus.REVERSED, 'Reversed'),
            (JournalStatus.CANCELLED, 'Cancelled'),
        ],
        default=JournalStatus.DRAFT,
        db_index=True,
        help_text="Journal status"
    )
    posted_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Timestamp when posted"
    )
    posted_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='posted_journals',
        null=True,
        blank=True,
        help_text="User who posted this journal"
    )
    
    # Period tracking
    period = models.ForeignKey(
        'AccountingPeriod',
        on_delete=models.PROTECT,
        related_name='journals',
        null=True,
        blank=True,
        help_text="Accounting period"
    )
    
    # Reversal tracking
    reversal_of = models.ForeignKey(
        'self',
        on_delete=models.PROTECT,
        related_name='reversals',
        null=True,
        blank=True,
        help_text="Original journal being reversed"
    )
    reversal_date = models.DateField(
        null=True,
        blank=True,
        help_text="Date of reversal"
    )
    reversal_reason = models.TextField(
        blank=True,
        help_text="Reason for reversal"
    )
    
    # Document attachments (defined in admin)
    # documents = models.ManyToManyField('Document', related_name='journals')
    
    class Meta:
        db_table = 'finance_journal'
        verbose_name = 'Journal'
        verbose_name_plural = 'Journals'
        ordering = ['-journal_date', '-journal_number']
        indexes = [
            models.Index(fields=['journal_date', 'status']),
            models.Index(fields=['source_module', 'source_document_id']),
            models.Index(fields=['period', 'status']),
            models.Index(fields=['status', 'posted_at']),
        ]
    
    def __str__(self):
        return f"{self.journal_number} - {self.journal_date}"
    
    def clean(self):
        """Validate journal before saving."""
        super().clean()
        
        # Check period is open if posting
        if self.status == JournalStatus.POSTED and self.period:
            from .period_controls import AccountingPeriod
            if self.period.status not in ['OPEN', 'SOFT_CLOSED']:
                raise ValidationError(
                    f"Cannot post to {self.period.status} period"
                )
        
        # Reversal must reference original journal
        if self.journal_type.code == JournalTypeEnum.REVERSAL and not self.reversal_of:
            raise ValidationError(
                "Reversal journal must reference original journal"
            )
    
    def save(self, *args, **kwargs):
        """Generate journal number if not set."""
        if not self.journal_number:
            self.journal_number = self._generate_journal_number()
        
        # Set idempotency key if not set
        if not self.idempotency_key:
            self.idempotency_key = f"JNL-{self.journal_number}-{self.created_at.isoformat()}"
        
        super().save(*args, **kwargs)
    
    def _generate_journal_number(self):
        """Generate unique journal number."""
        from django.db.models import Max
        
        year = self.journal_date.year
        prefix = f"JNL-{year}-"
        
        last_journal = Journal.objects.filter(
            journal_number__startswith=prefix
        ).aggregate(
            max_num=Max('journal_number')
        )
        
        if last_journal['max_num']:
            last_num = int(last_journal['max_num'].split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
        
        return f"{prefix}{new_num:05d}"
    
    @transaction.atomic
    def validate_balance(self):
        """
        Validate that journal debits equal credits.
        
        Returns:
            bool: True if balanced
        
        Raises:
            ValidationError: If not balanced
        """
        lines = self.lines.all()
        
        if not lines:
            raise ValidationError("Journal has no lines")
        
        total_debit = sum(line.debit_amount for line in lines)
        total_credit = sum(line.credit_amount for line in lines)
        
        diff = abs(total_debit - total_credit)
        
        if diff > Decimal(str(POSTING_TOLERANCE)):
            raise ValidationError(
                f"Journal not balanced. Debit: {total_debit}, "
                f"Credit: {total_credit}, Difference: {diff}"
            )
        
        return True
    
    @transaction.atomic
    def post(self, user):
        """
        Post this journal to the general ledger.
        
        Args:
            user: User posting the journal
        
        Raises:
            ValidationError: If journal cannot be posted
        """
        # Validate status
        if self.status == JournalStatus.POSTED:
            raise ValidationError("Journal already posted")
        
        if self.status == JournalStatus.CANCELLED:
            raise ValidationError("Cannot post cancelled journal")
        
        # Validate approval if required
        if self.journal_type.requires_approval:
            if self.approval_status != 'APPROVED':
                raise ValidationError("Journal requires approval before posting")
        
        # Validate balance
        self.validate_balance()
        
        # Validate period
        if not self.period:
            from .period_controls import AccountingPeriod
            self.period = AccountingPeriod.objects.get_period_for_date(
                self.journal_date
            )
        
        if self.period.status not in ['OPEN']:
            raise ValidationError(f"Period {self.period} is not open")
        
        # Post lines and update account balances
        for line in self.lines.all():
            line.account.update_balance(line.debit_amount, line.credit_amount)
        
        # Update journal status
        self.status = JournalStatus.POSTED
        self.posted_at = timezone.now()
        self.posted_by = user
        self.save(force_update=True)
        
        # Create audit event
        from .audit import AuditEvent
        AuditEvent.objects.create(
            event_type='JOURNAL_POSTED',
            user=user,
            entity_type='Journal',
            entity_id=str(self.id),
            action='POST',
            new_values={
                'journal_number': self.journal_number,
                'journal_date': str(self.journal_date),
                'status': self.status,
            }
        )
    
    @transaction.atomic
    def create_reversal(self, user, reversal_date, reason):
        """
        Create a reversal journal for this journal.
        
        Args:
            user: User creating the reversal
            reversal_date: Date of the reversal
            reason: Reason for reversal
        
        Returns:
            Journal: The reversal journal
        """
        if self.status != JournalStatus.POSTED:
            raise ValidationError("Only posted journals can be reversed")
        
        # Create reversal journal
        reversal = Journal.objects.create(
            journal_date=reversal_date,
            journal_type=JournalType.objects.get(code=JournalTypeEnum.REVERSAL),
            posting_profile=self.posting_profile,
            source_module=self.source_module,
            source_document_id=self.source_document_id,
            source_document_type=self.source_document_type,
            description=f"Reversal of {self.journal_number}: {reason}",
            status=JournalStatus.DRAFT,
            reversal_of=self,
            reversal_date=reversal_date,
            reversal_reason=reason,
            created_by=user,
        )
        
        # Create reversal lines (swap debits and credits)
        for line in self.lines.all():
            JournalLine.objects.create(
                journal=reversal,
                line_number=line.line_number,
                account=line.account,
                debit_amount=line.credit_amount,  # Swapped
                credit_amount=line.debit_amount,  # Swapped
                currency=line.currency,
                exchange_rate=line.exchange_rate,
                dimension_parcel=line.dimension_parcel,
                dimension_plot=line.dimension_plot,
                dimension_staff=line.dimension_staff,
                dimension_channel=line.dimension_channel,
                description=f"Reversal: {line.description}",
                metadata=line.metadata,
            )
        
        # Mark original as reversed
        self.status = JournalStatus.REVERSED
        self.save(force_update=True)
        
        return reversal


class JournalLine(ImmutableModel):
    """Journal line for individual account postings."""
    
    journal = models.ForeignKey(
        Journal,
        on_delete=models.PROTECT,
        related_name='lines',
        help_text="Parent journal"
    )
    line_number = models.IntegerField(
        help_text="Line number within journal"
    )
    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name='journal_lines',
        help_text="Account to post to"
    )
    
    # Amounts
    debit_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Debit amount"
    )
    credit_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Credit amount"
    )
    
    # Currency
    currency = models.CharField(
        max_length=3,
        default='KES',
        help_text="Currency code"
    )
    exchange_rate = models.DecimalField(
        max_digits=12,
        decimal_places=6,
        default=1,
        help_text="Exchange rate to base currency"
    )
    
    # Dimensions
    dimension_parcel = models.ForeignKey(
        Dimension,
        on_delete=models.PROTECT,
        related_name='journal_lines_parcel',
        null=True,
        blank=True,
        limit_choices_to={'dimension_type': 'PARCEL'},
        help_text="Parcel dimension"
    )
    dimension_plot = models.ForeignKey(
        Dimension,
        on_delete=models.PROTECT,
        related_name='journal_lines_plot',
        null=True,
        blank=True,
        limit_choices_to={'dimension_type': 'PLOT'},
        help_text="Plot dimension"
    )
    dimension_staff = models.ForeignKey(
        Dimension,
        on_delete=models.PROTECT,
        related_name='journal_lines_staff',
        null=True,
        blank=True,
        limit_choices_to={'dimension_type': 'STAFF'},
        help_text="Staff dimension"
    )
    dimension_channel = models.ForeignKey(
        Dimension,
        on_delete=models.PROTECT,
        related_name='journal_lines_channel',
        null=True,
        blank=True,
        limit_choices_to={'dimension_type': 'CHANNEL'},
        help_text="Channel dimension"
    )
    
    # Line description and metadata
    description = models.TextField(
        help_text="Line description"
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional metadata"
    )
    
    class Meta:
        db_table = 'finance_journal_line'
        verbose_name = 'Journal Line'
        verbose_name_plural = 'Journal Lines'
        ordering = ['journal', 'line_number']
        unique_together = [['journal', 'line_number']]
        indexes = [
            models.Index(fields=['journal', 'line_number']),
            models.Index(fields=['account', 'journal']),
        ]
        constraints = [
            models.CheckConstraint(
                check=Q(debit_amount__gte=0) & Q(credit_amount__gte=0),
                name="journal_line_non_negative"
            ),
            models.CheckConstraint(
                check=Q(debit_amount=0) | Q(credit_amount=0),
                name="journal_line_one_side_only"
            ),
            models.CheckConstraint(
                check=Q(debit_amount__gt=0) | Q(credit_amount__gt=0),
                name="journal_line_non_zero"
            ),
        ]
    
    def __str__(self):
        return f"{self.journal.journal_number} - Line {self.line_number}"
    
    def clean(self):
        """Validate journal line."""
        super().clean()
        
        # Cannot have both debit and credit
        if self.debit_amount > 0 and self.credit_amount > 0:
            raise ValidationError(
                "Line cannot have both debit and credit amounts"
            )
        
        # Must have at least one amount
        if self.debit_amount == 0 and self.credit_amount == 0:
            raise ValidationError(
                "Line must have either debit or credit amount"
            )
        
        # Check dimension requirements
        if self.account.requires_dimension:
            required_dims = self.account.allowed_dimension_types
            if 'PARCEL' in required_dims and not self.dimension_parcel:
                raise ValidationError("Parcel dimension required for this account")
            if 'PLOT' in required_dims and not self.dimension_plot:
                raise ValidationError("Plot dimension required for this account")
            if 'STAFF' in required_dims and not self.dimension_staff:
                raise ValidationError("Staff dimension required for this account")
            if 'CHANNEL' in required_dims and not self.dimension_channel:
                raise ValidationError("Channel dimension required for this account")
    
    @property
    def amount(self):
        """Get the non-zero amount (debit or credit)."""
        return self.debit_amount if self.debit_amount > 0 else self.credit_amount
    
    @property
    def side(self):
        """Get the side of this line (DEBIT or CREDIT)."""
        return 'DEBIT' if self.debit_amount > 0 else 'CREDIT'





