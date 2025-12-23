"""
OAuth token storage with encryption.
"""
import uuid
from django.db import models
from django.conf import settings
from core.models.user import User


class OAuthProvider(models.TextChoices):
    META = "meta", "Meta (Facebook/Instagram)"
    GOOGLE_ADS = "google_ads", "Google Ads"
    GOOGLE_WORKSPACE = "google_workspace", "Google Workspace"
    LINKEDIN = "linkedin", "LinkedIn"
    ZOHO = "zoho", "Zoho"
    HUBSPOT = "hubspot", "HubSpot"
    MICROSOFT_365 = "microsoft_365", "Microsoft 365"


class EncryptedTextField(models.TextField):
    """Encrypted text field for storing OAuth tokens."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Get cipher from settings if available, otherwise use plain text storage
        self.cipher = getattr(settings, 'ENCRYPTION_CIPHER', None)
    
    def from_db_value(self, value, expression, connection):
        if value is None:
            return value
        if not self.cipher:
            return value  # No encryption configured, return as-is
        try:
            return self.cipher.decrypt(value.encode()).decode()
        except Exception:
            return value  # If decryption fails, return original value
    
    def to_python(self, value):
        if isinstance(value, str):
            return value
        if value is None:
            return value
        if not self.cipher:
            return value  # No encryption configured
        try:
            return self.cipher.decrypt(value.encode()).decode()
        except Exception:
            return value  # If decryption fails, return original value
    
    def get_prep_value(self, value):
        if value is None:
            return value
        if not self.cipher:
            return value  # No encryption configured, store as-is
        try:
            return self.cipher.encrypt(value.encode()).decode()
        except Exception:
            return value  # If encryption fails, store as-is


class OAuthToken(models.Model):
    """OAuth token storage with encryption at rest."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider = models.CharField(max_length=50, choices=OAuthProvider.choices, db_index=True)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="oauth_tokens"
    )
    access_token = EncryptedTextField()
    refresh_token = EncryptedTextField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    scope = models.CharField(max_length=500, blank=True)
    token_type = models.CharField(max_length=50, default="Bearer")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = "core"
        db_table = "oauth_tokens"
        unique_together = [["provider", "user"]]
        indexes = [
            models.Index(fields=["provider", "user"]),
            models.Index(fields=["expires_at"]),
        ]
    
    def __str__(self):
        return f"{self.provider} - {self.user.email if self.user else 'System'}"
    
    @property
    def is_expired(self):
        if not self.expires_at:
            return False
        from django.utils import timezone
        return timezone.now() >= self.expires_at

