"""Chart of Accounts models."""

from django.db import models
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError
from .base import BaseModel
from finance.constants import AccountType as AccountTypeEnum, NORMAL_BALANCES


class LocationSegment(BaseModel):
    """Location segments for chart of accounts (e.g., Machakos, Juja, Ruiru)."""
    
    code = models.CharField(
        max_length=10,
        unique=True,
        validators=[RegexValidator(r'^[A-Z]{3}$', 'Must be 3 uppercase letters')],
        help_text="3-letter location code (e.g., KCK for Machakos)"
    )
    name = models.CharField(
        max_length=100,
        help_text="Location name"
    )
    region = models.CharField(
        max_length=100,
        blank=True,
        help_text="Region or county"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this location is active"
    )
    
    class Meta:
        db_table = 'finance_location_segment'
        verbose_name = 'Location Segment'
        verbose_name_plural = 'Location Segments'
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class ProjectSegment(BaseModel):
    """Project segments for tracking specific developments."""
    
    code = models.CharField(
        max_length=20,
        unique=True,
        help_text="Project code"
    )
    name = models.CharField(
        max_length=200,
        help_text="Project name"
    )
    description = models.TextField(
        blank=True,
        help_text="Project description"
    )
    location = models.ForeignKey(
        LocationSegment,
        on_delete=models.PROTECT,
        related_name='projects',
        null=True,
        blank=True,
        help_text="Primary location for this project"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('PLANNING', 'Planning'),
            ('ACTIVE', 'Active'),
            ('COMPLETED', 'Completed'),
            ('SUSPENDED', 'Suspended'),
        ],
        default='PLANNING',
        help_text="Project status"
    )
    start_date = models.DateField(
        null=True,
        blank=True,
        help_text="Project start date"
    )
    end_date = models.DateField(
        null=True,
        blank=True,
        help_text="Project end date"
    )
    
    class Meta:
        db_table = 'finance_project_segment'
        verbose_name = 'Project Segment'
        verbose_name_plural = 'Project Segments'
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class CostCenter(BaseModel):
    """Cost centers for departmental tracking."""
    
    code = models.CharField(
        max_length=20,
        unique=True,
        help_text="Cost center code"
    )
    name = models.CharField(
        max_length=200,
        help_text="Cost center name"
    )
    description = models.TextField(
        blank=True,
        help_text="Cost center description"
    )
    manager = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='managed_cost_centers',
        null=True,
        blank=True,
        help_text="Cost center manager"
    )
    parent_cost_center = models.ForeignKey(
        'self',
        on_delete=models.PROTECT,
        related_name='sub_cost_centers',
        null=True,
        blank=True,
        help_text="Parent cost center for hierarchy"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this cost center is active"
    )
    
    class Meta:
        db_table = 'finance_cost_center'
        verbose_name = 'Cost Center'
        verbose_name_plural = 'Cost Centers'
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class AccountType(BaseModel):
    """Account types (Asset, Liability, Equity, Revenue, Expense)."""
    
    code = models.CharField(
        max_length=20,
        unique=True,
        choices=[
            (AccountTypeEnum.ASSET, 'Asset'),
            (AccountTypeEnum.LIABILITY, 'Liability'),
            (AccountTypeEnum.EQUITY, 'Equity'),
            (AccountTypeEnum.REVENUE, 'Revenue'),
            (AccountTypeEnum.EXPENSE, 'Expense'),
        ],
        help_text="Account type code"
    )
    name = models.CharField(
        max_length=100,
        help_text="Account type name"
    )
    normal_balance = models.CharField(
        max_length=10,
        choices=[
            ('DEBIT', 'Debit'),
            ('CREDIT', 'Credit'),
        ],
        help_text="Normal balance side"
    )
    description = models.TextField(
        blank=True,
        help_text="Account type description"
    )
    
    class Meta:
        db_table = 'finance_account_type'
        verbose_name = 'Account Type'
        verbose_name_plural = 'Account Types'
        ordering = ['code']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        """Auto-set normal balance based on account type."""
        if not self.normal_balance:
            self.normal_balance = NORMAL_BALANCES.get(self.code, 'DEBIT')
        super().save(*args, **kwargs)


class Account(BaseModel):
    """Chart of accounts with segments and dimensions."""
    
    code = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Account code (e.g., 1100-001-KCK)"
    )
    name = models.CharField(
        max_length=200,
        help_text="Account name"
    )
    account_type = models.ForeignKey(
        AccountType,
        on_delete=models.PROTECT,
        related_name='accounts',
        help_text="Account type"
    )
    parent_account = models.ForeignKey(
        'self',
        on_delete=models.PROTECT,
        related_name='sub_accounts',
        null=True,
        blank=True,
        help_text="Parent account for hierarchy"
    )
    location_segment = models.ForeignKey(
        LocationSegment,
        on_delete=models.PROTECT,
        related_name='accounts',
        null=True,
        blank=True,
        help_text="Location segment"
    )
    project_segment = models.ForeignKey(
        ProjectSegment,
        on_delete=models.PROTECT,
        related_name='accounts',
        null=True,
        blank=True,
        help_text="Project segment"
    )
    cost_center = models.ForeignKey(
        CostCenter,
        on_delete=models.PROTECT,
        related_name='accounts',
        null=True,
        blank=True,
        help_text="Cost center"
    )
    
    # Account properties
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this account is active"
    )
    is_control_account = models.BooleanField(
        default=False,
        help_text="Whether this is a control account (subledger driven)"
    )
    requires_dimension = models.BooleanField(
        default=False,
        help_text="Whether dimensions are required for posting"
    )
    allowed_dimension_types = models.JSONField(
        default=list,
        blank=True,
        help_text="List of allowed dimension types (PARCEL, PLOT, STAFF, CHANNEL)"
    )
    
    # Balance tracking
    opening_balance = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Opening balance"
    )
    current_balance = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Current balance"
    )
    
    # Metadata
    description = models.TextField(
        blank=True,
        help_text="Account description"
    )
    notes = models.TextField(
        blank=True,
        help_text="Additional notes"
    )
    
    class Meta:
        db_table = 'finance_account'
        verbose_name = 'Account'
        verbose_name_plural = 'Accounts'
        ordering = ['code']
        indexes = [
            models.Index(fields=['code']),
            models.Index(fields=['account_type', 'is_active']),
            models.Index(fields=['location_segment', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.code} - {self.name}"
    
    def clean(self):
        """Validate account configuration."""
        super().clean()
        
        # Control accounts cannot have dimensions
        if self.is_control_account and self.requires_dimension:
            raise ValidationError(
                "Control accounts cannot require dimensions"
            )
        
        # Validate parent account type matches
        if self.parent_account:
            if self.account_type != self.parent_account.account_type:
                raise ValidationError(
                    "Parent account must be of the same type"
                )
    
    @property
    def normal_balance(self):
        """Get normal balance side for this account."""
        return self.account_type.normal_balance
    
    def get_balance(self, as_of_date=None):
        """
        Get account balance as of a specific date.
        
        Args:
            as_of_date: Date to calculate balance (None = current balance)
        
        Returns:
            Decimal balance
        """
        if as_of_date is None:
            return self.current_balance
        
        # Calculate from journal lines up to date
        from .journal import JournalLine, Journal
        from finance.constants import JournalStatus
        
        lines = JournalLine.objects.filter(
            account=self,
            journal__status=JournalStatus.POSTED,
            journal__journal_date__lte=as_of_date
        )
        
        debit_total = sum(line.debit_amount for line in lines)
        credit_total = sum(line.credit_amount for line in lines)
        
        if self.normal_balance == 'DEBIT':
            return self.opening_balance + debit_total - credit_total
        else:
            return self.opening_balance + credit_total - debit_total
    
    def update_balance(self, debit_amount, credit_amount):
        """
        Update account balance.
        
        Args:
            debit_amount: Amount debited
            credit_amount: Amount credited
        """
        if self.normal_balance == 'DEBIT':
            self.current_balance += debit_amount - credit_amount
        else:
            self.current_balance += credit_amount - debit_amount
        
        self.save(update_fields=['current_balance'])


class Dimension(BaseModel):
    """Dimensions for analytical accounting (parcel, plot, staff, channel)."""
    
    dimension_type = models.CharField(
        max_length=20,
        choices=[
            ('PARCEL', 'Parcel'),
            ('PLOT', 'Plot'),
            ('STAFF', 'Staff'),
            ('CHANNEL', 'Channel'),
            ('CUSTOMER', 'Customer'),
            ('PROJECT', 'Project'),
        ],
        db_index=True,
        help_text="Type of dimension"
    )
    entity_id = models.CharField(
        max_length=100,
        db_index=True,
        help_text="ID of the entity (parcel_id, plot_id, staff_id, etc.)"
    )
    entity_name = models.CharField(
        max_length=200,
        help_text="Name of the entity for display"
    )
    entity_code = models.CharField(
        max_length=50,
        blank=True,
        help_text="Code of the entity (e.g., parcel number, staff code)"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this dimension is active"
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional metadata about the dimension entity"
    )
    
    class Meta:
        db_table = 'finance_dimension'
        verbose_name = 'Dimension'
        verbose_name_plural = 'Dimensions'
        unique_together = [['dimension_type', 'entity_id']]
        indexes = [
            models.Index(fields=['dimension_type', 'entity_id']),
            models.Index(fields=['dimension_type', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.dimension_type}: {self.entity_name}"





