"""
Inventory, pricing, and reservation rules.
"""
import uuid
from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from django.conf import settings
from .land_assets import Plot


class InventoryStatus(models.TextChoices):
    """Mutually exclusive inventory statuses."""
    AVAILABLE = "available", "Available"
    RESERVED = "reserved", "Reserved"
    SOLD_PENDING = "sold_pending", "Sold Pending"
    SOLD_COMPLETE = "sold_complete", "Sold Complete"
    BLOCKED = "blocked", "Blocked"


class PriceList(models.Model):
    """
    Versioned price list for pricing control.
    """
    
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("active", "Active"),
        ("archived", "Archived"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    version = models.CharField(max_length=20)
    description = models.TextField(blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    effective_from = models.DateTimeField(null=True, blank=True)
    effective_to = models.DateTimeField(null=True, blank=True)
    
    # Approval
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_price_lists"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_price_lists"
    )
    
    class Meta:
        db_table = "price_lists"
        unique_together = [["name", "version"]]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["effective_from", "effective_to"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.name} v{self.version}"


class PriceListItem(models.Model):
    """
    Individual item in price list.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    price_list = models.ForeignKey(
        PriceList,
        on_delete=models.CASCADE,
        related_name="items"
    )
    plot = models.ForeignKey(
        Plot,
        on_delete=models.CASCADE,
        related_name="price_list_items"
    )
    
    # Pricing
    base_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Tax treatment
    tax_treatment = models.CharField(
        max_length=50,
        choices=[
            ("taxable", "Taxable"),
            ("exempt", "Exempt"),
            ("zero_rated", "Zero Rated"),
        ],
        default="taxable"
    )
    tax_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "price_list_items"
        unique_together = [["price_list", "plot"]]
        app_label = "core"
    
    def __str__(self):
        return f"{self.plot} - {self.base_price} {self.currency}"


class PlotInventory(models.Model):
    """
    Plot inventory status tracking.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plot = models.OneToOneField(
        Plot,
        on_delete=models.CASCADE,
        related_name="inventory"
    )
    
    # Status (mutually exclusive)
    status = models.CharField(
        max_length=20,
        choices=InventoryStatus.choices,
        default=InventoryStatus.AVAILABLE
    )
    
    # Current price list version
    current_price_list = models.ForeignKey(
        PriceList,
        on_delete=models.PROTECT,
        related_name="inventory_items",
        null=True,
        blank=True
    )
    current_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Tax treatment
    tax_treatment = models.CharField(
        max_length=50,
        choices=[
            ("taxable", "Taxable"),
            ("exempt", "Exempt"),
            ("zero_rated", "Zero Rated"),
        ],
        default="taxable"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "plot_inventory"
        indexes = [
            models.Index(fields=["status"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.plot} - {self.get_status_display()}"
    
    def set_status(self, new_status):
        """Set inventory status (ensures mutual exclusivity)."""
        if new_status not in [choice[0] for choice in InventoryStatus.choices]:
            raise ValueError(f"Invalid status: {new_status}")
        
        self.status = new_status
        self.save()


class Reservation(models.Model):
    """
    Reservation that locks a plot and creates payment schedule.
    """
    
    STATUS_CHOICES = [
        ("active", "Active"),
        ("expired", "Expired"),
        ("converted", "Converted"),
        ("cancelled", "Cancelled"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plot = models.ForeignKey(
        Plot,
        on_delete=models.PROTECT,
        related_name="reservations"
    )
    customer = models.ForeignKey(
        "core.Party",
        on_delete=models.PROTECT,
        related_name="reservations"
    )
    
    # Reservation details
    reservation_number = models.CharField(max_length=50, unique=True, db_index=True)
    reservation_date = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateTimeField()
    
    # Pricing (locked at reservation time)
    price_list_version = models.ForeignKey(
        PriceList,
        on_delete=models.PROTECT,
        related_name="reservations"
    )
    locked_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    tax_treatment = models.CharField(
        max_length=50,
        choices=[
            ("taxable", "Taxable"),
            ("exempt", "Exempt"),
            ("zero_rated", "Zero Rated"),
        ],
        default="taxable"
    )
    
    # Payment schedule (auto-created)
    payment_schedule_created = models.BooleanField(default=False)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")
    
    # Extension
    extension_approved = models.BooleanField(default=False)
    extension_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_reservation_extensions"
    )
    extension_approved_at = models.DateTimeField(null=True, blank=True)
    extended_expiry_date = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_reservations"
    )
    
    class Meta:
        db_table = "reservations"
        indexes = [
            models.Index(fields=["reservation_number"]),
            models.Index(fields=["status"]),
            models.Index(fields=["expiry_date"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Reservation {self.reservation_number} - {self.plot}"
    
    def save(self, *args, **kwargs):
        """Auto-generate reservation number and create payment schedule."""
        if not self.reservation_number:
            self.reservation_number = f"RES-{uuid.uuid4().hex[:8].upper()}"
        
        super().save(*args, **kwargs)
        
        # Create payment schedule if not created
        if not self.payment_schedule_created:
            self.create_payment_schedule()
    
    def create_payment_schedule(self):
        """Create standard payment schedule automatically."""
        from .finance import PaymentSchedule, PaymentScheduleItem
        
        schedule = PaymentSchedule.objects.create(
            reservation=self,
            total_amount=self.locked_price,
            currency=self.currency
        )
        
        # Create default payment schedule items
        # This is a simplified version - you'd configure this based on your business rules
        PaymentScheduleItem.objects.create(
            schedule=schedule,
            due_date=self.reservation_date,
            amount=self.locked_price * Decimal("0.2"),  # 20% deposit
            item_type="deposit"
        )
        
        self.payment_schedule_created = True
        self.save()
    
    def is_expired(self):
        """Check if reservation is expired."""
        expiry = self.extended_expiry_date or self.expiry_date
        return timezone.now() > expiry
    
    def extend_reservation(self, new_expiry_date, approved_by):
        """Extend reservation with approval."""
        if not self.is_expired():
            self.extension_approved = True
            self.extension_approved_by = approved_by
            self.extension_approved_at = timezone.now()
            self.extended_expiry_date = new_expiry_date
            self.save()
        else:
            raise ValueError("Cannot extend expired reservation")
    
    def auto_release_if_expired(self):
        """Auto-release plot if reservation expired and no extension."""
        if self.is_expired() and not self.extension_approved:
            self.status = "expired"
            self.plot.inventory.status = InventoryStatus.AVAILABLE
            self.plot.inventory.save()
            self.save()


class Quote(models.Model):
    """
    Quote storing exact price list version used.
    """
    
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("sent", "Sent"),
        ("accepted", "Accepted"),
        ("rejected", "Rejected"),
        ("expired", "Expired"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plot = models.ForeignKey(
        Plot,
        on_delete=models.PROTECT,
        related_name="quotes"
    )
    customer = models.ForeignKey(
        "core.Party",
        on_delete=models.PROTECT,
        related_name="quotes"
    )
    
    # Quote details
    quote_number = models.CharField(max_length=50, unique=True, db_index=True)
    quote_date = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateTimeField()
    
    # Price list version (exact version used)
    price_list_version = models.ForeignKey(
        PriceList,
        on_delete=models.PROTECT,
        related_name="quotes"
    )
    quoted_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    tax_treatment = models.CharField(
        max_length=50,
        choices=[
            ("taxable", "Taxable"),
            ("exempt", "Exempt"),
            ("zero_rated", "Zero Rated"),
        ],
        default="taxable"
    )
    
    # Fee waivers and special terms (require approval)
    fee_waivers = models.JSONField(default=list, blank=True)
    special_terms = models.TextField(blank=True)
    requires_approval = models.BooleanField(default=False)
    approval_request = models.ForeignKey(
        "core.ApprovalRequest",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="quotes"
    )
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_quotes"
    )
    
    class Meta:
        db_table = "quotes"
        indexes = [
            models.Index(fields=["quote_number"]),
            models.Index(fields=["status"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Quote {self.quote_number} - {self.plot}"
    
    def save(self, *args, **kwargs):
        """Auto-generate quote number."""
        if not self.quote_number:
            self.quote_number = f"QUO-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)





