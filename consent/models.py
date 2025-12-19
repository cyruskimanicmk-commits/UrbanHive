from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


class Consent(models.Model):
    """Model for storing user consent records."""
    
    CONSENT_TYPE_CHOICES = [
        ("marketing", "Marketing Communications"),
        ("email", "Email Notifications"),
        ("sms", "SMS Notifications"),
        ("analytics", "Analytics Tracking"),
        ("cookies", "Cookie Consent"),
        ("data_processing", "Data Processing"),
        ("third_party", "Third Party Sharing"),
        ("other", "Other"),
    ]
    
    STATUS_CHOICES = [
        ("granted", "Granted"),
        ("revoked", "Revoked"),
        ("pending", "Pending"),
        ("expired", "Expired"),
    ]
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="consents",
        help_text="The user who gave or revoked consent",
    )
    consent_type = models.CharField(
        max_length=50,
        choices=CONSENT_TYPE_CHOICES,
        help_text="Type of consent being granted or revoked",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
        help_text="Current status of the consent",
    )
    timestamp = models.DateTimeField(
        auto_now_add=True,
        help_text="When the consent was given or revoked",
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP address from which consent was given",
    )
    user_agent = models.TextField(
        blank=True,
        help_text="User agent string from the browser/device",
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional metadata about the consent",
    )
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Optional expiration date for the consent",
    )
    
    class Meta:
        verbose_name = "Consent"
        verbose_name_plural = "Consents"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["user", "consent_type", "-timestamp"]),
            models.Index(fields=["status", "-timestamp"]),
            models.Index(fields=["user", "-timestamp"]),
        ]
        unique_together = [["user", "consent_type", "timestamp"]]
    
    def __str__(self):
        return f"{self.user.email} - {self.get_consent_type_display()} ({self.get_status_display()})"
    
    @property
    def is_active(self):
        """Check if consent is currently active."""
        if self.status != "granted":
            return False
        if self.expires_at and self.expires_at < timezone.now():
            return False
        return True
    
    @property
    def is_expired(self):
        """Check if consent has expired."""
        if self.expires_at and self.expires_at < timezone.now():
            return True
        return False
    
    def save(self, *args, **kwargs):
        """Override save to update expires_at if consent expires."""
        if self.status == "expired" and not self.expires_at:
            self.expires_at = timezone.now()
        super().save(*args, **kwargs)
    
    @classmethod
    def get_latest_consent(cls, user, consent_type=None):
        """
        Get the latest consent record for a user.
        
        Args:
            user: The user instance or user ID
            consent_type: Optional consent type filter
        
        Returns:
            Consent instance or None
        """
        queryset = cls.objects.filter(user=user)
        
        if consent_type:
            queryset = queryset.filter(consent_type=consent_type)
        
        return queryset.first()
    
    @classmethod
    def get_latest_consent_per_user(cls, consent_type=None):
        """
        Get the latest consent for each user.
        
        Args:
            consent_type: Optional consent type filter
        
        Returns:
            QuerySet of Consent instances with latest consent per user
        """
        from django.db.models import Max
        
        queryset = cls.objects.values("user").annotate(
            latest_timestamp=Max("timestamp")
        )
        
        if consent_type:
            queryset = queryset.filter(consent_type=consent_type)
        
        # Get the actual consent objects
        latest_consents = []
        for item in queryset:
            consent = cls.objects.filter(
                user=item["user"],
                timestamp=item["latest_timestamp"]
            )
            if consent_type:
                consent = consent.filter(consent_type=consent_type)
            latest_consent = consent.first()
            if latest_consent:
                latest_consents.append(latest_consent)
        
        return latest_consents
    
    @classmethod
    def has_active_consent(cls, user, consent_type):
        """
        Check if a user has active consent for a given type.
        
        Args:
            user: The user instance
            consent_type: The type of consent to check
        
        Returns:
            Boolean indicating if user has active consent
        """
        latest_consent = cls.get_latest_consent(user, consent_type)
        if not latest_consent:
            return False
        return latest_consent.is_active
    
    @classmethod
    def grant_consent(cls, user, consent_type, ip_address=None, user_agent=None, metadata=None, expires_at=None):
        """
        Helper method to grant consent for a user.
        
        Args:
            user: The user instance
            consent_type: Type of consent
            ip_address: IP address (optional)
            user_agent: User agent string (optional)
            metadata: Additional metadata (optional)
            expires_at: Expiration date (optional)
        
        Returns:
            Consent instance
        """
        return cls.objects.create(
            user=user,
            consent_type=consent_type,
            status="granted",
            ip_address=ip_address,
            user_agent=user_agent or "",
            metadata=metadata or {},
            expires_at=expires_at,
        )
    
    @classmethod
    def revoke_consent(cls, user, consent_type, ip_address=None, user_agent=None, metadata=None):
        """
        Helper method to revoke consent for a user.
        
        Args:
            user: The user instance
            consent_type: Type of consent to revoke
            ip_address: IP address (optional)
            user_agent: User agent string (optional)
            metadata: Additional metadata (optional)
        
        Returns:
            Consent instance
        """
        return cls.objects.create(
            user=user,
            consent_type=consent_type,
            status="revoked",
            ip_address=ip_address,
            user_agent=user_agent or "",
            metadata=metadata or {},
        )
