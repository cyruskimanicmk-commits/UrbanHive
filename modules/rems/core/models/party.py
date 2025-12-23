"""
Master Party model - single source of truth for all persons.
Each person exists once as a Party, then links to Lead, Customer, Vendor, or Staff profiles.
"""
import uuid
import hashlib
from django.conf import settings
from django.db import models
from django.core.validators import RegexValidator


class Party(models.Model):
    """
    Master Party record - single source of truth for all persons.
    Links to Lead, Customer, Vendor, or Staff profiles as needed.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Identity - deterministic keys for deduplication
    email = models.EmailField(db_index=True, blank=True)
    phone = models.CharField(
        max_length=20,
        db_index=True,
        blank=True,
        validators=[RegexValidator(
            regex=r'^\+?1?\d{9,15}$',
            message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed."
        )]
    )
    national_id = models.CharField(max_length=20, db_index=True, blank=True)
    kra_pin = models.CharField(max_length=20, db_index=True, blank=True)
    
    # Cookie/device identifiers for web deduplication
    cookie_identifier = models.CharField(max_length=255, db_index=True, blank=True)
    
    # Basic attributes
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    company_name = models.CharField(max_length=255, blank=True)
    
    # Deduplication fingerprint
    fingerprint = models.CharField(max_length=64, db_index=True, unique=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_parties"
    )
    
    class Meta:
        db_table = "parties"
        verbose_name_plural = "Parties"
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["phone"]),
            models.Index(fields=["national_id"]),
            models.Index(fields=["fingerprint"]),
        ]
        app_label = "core"
    
    def __str__(self):
        name = f"{self.first_name} {self.last_name}".strip()
        return name or self.email or self.phone or str(self.id)
    
    def save(self, *args, **kwargs):
        """Generate fingerprint for deduplication."""
        if not self.fingerprint:
            self.fingerprint = self._generate_fingerprint()
        super().save(*args, **kwargs)
    
    def _generate_fingerprint(self):
        """Generate deterministic fingerprint from available identifiers."""
        identifiers = []
        if self.email:
            identifiers.append(f"email:{self.email.lower().strip()}")
        if self.phone:
            identifiers.append(f"phone:{self.phone.strip()}")
        if self.national_id:
            identifiers.append(f"national_id:{self.national_id.strip()}")
        if self.cookie_identifier:
            identifiers.append(f"cookie:{self.cookie_identifier.strip()}")
        
        if not identifiers:
            # Fallback to UUID-based fingerprint
            return hashlib.sha256(str(self.id).encode()).hexdigest()
        
        data = "|".join(sorted(identifiers))
        return hashlib.sha256(data.encode()).hexdigest()
    
    @property
    def full_name(self):
        """Return full name."""
        return f"{self.first_name} {self.last_name}".strip() or self.email or self.phone
    
    def get_profile_type(self):
        """Get the primary profile type (Lead, Customer, Vendor, Staff)."""
        if hasattr(self, 'staff_profile') and self.staff_profile:
            return 'Staff'
        if hasattr(self, 'customer_profile') and self.customer_profile:
            return 'Customer'
        if hasattr(self, 'vendor_profile') and self.vendor_profile:
            return 'Vendor'
        if hasattr(self, 'lead_profile') and self.lead_profile:
            return 'Lead'
        return None


class PartyProfile(models.Model):
    """
    Abstract base for profile types linked to Party.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    party = models.OneToOneField(
        Party,
        on_delete=models.CASCADE,
        related_name="%(class)s_profile"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        abstract = True


class LeadProfile(PartyProfile):
    """Lead profile linked to Party."""
    
    # Lead-specific fields
    source = models.CharField(max_length=50, db_index=True)
    campaign = models.CharField(max_length=255, blank=True)
    ad_set = models.CharField(max_length=255, blank=True)
    creative = models.CharField(max_length=255, blank=True)
    landing_page = models.URLField(blank=True)
    referrer = models.URLField(blank=True)
    gclid = models.CharField(max_length=255, blank=True, db_index=True)
    fbclid = models.CharField(max_length=255, blank=True, db_index=True)
    
    # Consent
    consent_status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("granted", "Granted"),
            ("revoked", "Revoked"),
            ("expired", "Expired"),
        ],
        default="pending"
    )
    consent_granted_at = models.DateTimeField(null=True, blank=True)
    consent_expires_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = "lead_profiles"
        app_label = "core"
    
    def __str__(self):
        return f"Lead: {self.party}"


class CustomerProfile(PartyProfile):
    """Customer profile linked to Party."""
    
    # Customer-specific fields
    kyc_verified = models.BooleanField(default=False)
    kyc_verified_at = models.DateTimeField(null=True, blank=True)
    kyc_verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="kyc_verified_customers"
    )
    
    # Consent flags
    consent_marketing = models.BooleanField(default=False)
    consent_contact = models.BooleanField(default=True)
    consent_sms = models.BooleanField(default=True)
    
    class Meta:
        db_table = "customer_profiles"
        app_label = "core"
    
    def __str__(self):
        return f"Customer: {self.party}"


class VendorProfile(PartyProfile):
    """Vendor profile linked to Party."""
    
    # Vendor-specific fields
    vendor_type = models.CharField(
        max_length=50,
        choices=[
            ("broker", "Broker"),
            ("surveyor", "Surveyor"),
            ("lawyer", "Lawyer"),
            ("contractor", "Contractor"),
            ("supplier", "Supplier"),
            ("other", "Other"),
        ]
    )
    kyc_verified = models.BooleanField(default=False)
    tax_details = models.JSONField(default=dict, blank=True)
    contract_terms = models.TextField(blank=True)
    approved_payment_methods = models.JSONField(default=list, blank=True)
    
    class Meta:
        db_table = "vendor_profiles"
        app_label = "core"
    
    def __str__(self):
        return f"Vendor: {self.party}"


class StaffProfile(PartyProfile):
    """Staff profile linked to Party."""
    
    # Staff-specific fields
    employee_id = models.CharField(max_length=50, unique=True, db_index=True)
    branch = models.CharField(max_length=100, blank=True)
    territory = models.CharField(max_length=100, blank=True)
    department = models.CharField(max_length=100, blank=True)
    position = models.CharField(max_length=100, blank=True)
    hire_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = "staff_profiles"
        app_label = "core"
    
    def __str__(self):
        return f"Staff: {self.party} ({self.employee_id})"





