from django.db import models


class Customer(models.Model):
    full_name = models.CharField(max_length=255)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20)
    national_id = models.CharField(max_length=20, blank=True)
    kra_pin = models.CharField(max_length=20, blank=True)
    consent_marketing = models.BooleanField(default=False)
    consent_contact = models.BooleanField(default=True)
    consent_sms = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.full_name} ({self.phone})"

    class Meta:
        app_label = "sales"


class PaymentPlan(models.Model):
    name = models.CharField(max_length=100)
    deposit_percent = models.DecimalField(max_digits=5, decimal_places=2, default=20)
    months = models.PositiveIntegerField(default=12)
    description = models.TextField(blank=True)

    def __str__(self) -> str:
        return f"{self.name} - {self.months} months"

    class Meta:
        app_label = "sales"


class Booking(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="bookings")
    parcel = models.ForeignKey("properties.Parcel", on_delete=models.PROTECT, related_name="bookings")
    booking_reference = models.CharField(max_length=30, unique=True)
    price_kes = models.DecimalField(max_digits=12, decimal_places=2)
    plan = models.ForeignKey(PaymentPlan, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=20, choices=(
        ("pending", "Pending"),
        ("active", "Active"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ), default="pending")
    reserved_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.booking_reference

    class Meta:
        app_label = "sales"


class Payment(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="payments")
    amount_kes = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=20, choices=(
        ("mpesa", "M-Pesa"),
        ("bank", "Bank"),
        ("cash", "Cash"),
    ))
    # Unique receipt for idempotency. Allows null to avoid enforcing uniqueness on missing values.
    mpesa_receipt = models.CharField(max_length=50, blank=True, null=True, unique=True)
    paid_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.method} - {self.amount_kes}"

    class Meta:
        indexes = [
            models.Index(fields=["mpesa_receipt"]),
            models.Index(fields=["method", "paid_at"]),
        ]
        app_label = "sales"


class KYCSubmission(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="kyc_submissions", null=True, blank=True)
    full_name = models.CharField(max_length=255)
    national_id_hash = models.CharField(max_length=128)
    kra_pin_hash = models.CharField(max_length=128, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20)
    data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "sales"


class Appointment(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    project = models.ForeignKey("properties.Project", on_delete=models.SET_NULL, null=True, blank=True)
    parcel = models.ForeignKey("properties.Parcel", on_delete=models.SET_NULL, null=True, blank=True)
    scheduled_at = models.DateTimeField()
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "sales"


class Contract(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="contract")
    status = models.CharField(max_length=20, choices=(
        ("draft", "Draft"),
        ("sent", "Sent"),
        ("signed", "Signed"),
        ("cancelled", "Cancelled"),
    ), default="draft")
    document_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "sales"


