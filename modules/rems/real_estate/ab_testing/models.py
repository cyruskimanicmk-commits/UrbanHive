"""
A/B Testing models.
"""
import random
import hashlib
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator

User = get_user_model()


class ABTest(models.Model):
    """
    Model for A/B tests.
    
    Defines test configuration including variants, traffic split, and conversion goals.
    """
    
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("active", "Active"),
        ("paused", "Paused"),
        ("completed", "Completed"),
    ]
    
    name = models.CharField(
        max_length=255,
        unique=True,
        help_text="Unique name for the A/B test (e.g., 'homepage_cta_button')",
    )
    description = models.TextField(
        blank=True,
        help_text="Description of what this test is measuring",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="draft",
        db_index=True,
        help_text="Current status of the test",
    )
    
    # Variant Configuration
    variant_a_name = models.CharField(
        max_length=100,
        default="Control",
        help_text="Name of variant A (control)",
    )
    variant_b_name = models.CharField(
        max_length=100,
        default="Variant",
        help_text="Name of variant B (test)",
    )
    traffic_split = models.IntegerField(
        default=50,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Percentage of traffic to assign to variant B (0-100). Remaining goes to A.",
    )
    
    # Conversion Goal
    conversion_goal = models.CharField(
        max_length=255,
        help_text="Conversion goal identifier (e.g., 'button_click', 'form_submit', 'purchase')",
    )
    
    # Test Period
    start_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the test should start (null for immediate start)",
    )
    end_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the test should end (optional)",
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_ab_tests",
        help_text="User who created this test",
    )
    
    class Meta:
        verbose_name = "A/B Test"
        verbose_name_plural = "A/B Tests"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["name"]),
        ]
        app_label = "ab_testing"
    
    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"
    
    @property
    def is_active(self):
        """Check if test is currently active."""
        if self.status != "active":
            return False
        
        now = timezone.now()
        
        # Check start date
        if self.start_date and now < self.start_date:
            return False
        
        # Check end date
        if self.end_date and now > self.end_date:
            return False
        
        return True
    
    @property
    def variant_a_percentage(self):
        """Get percentage for variant A."""
        return 100 - self.traffic_split
    
    def get_variant_for_user(self, user_or_session_id):
        """
        Get assigned variant for a user or session.
        
        Uses consistent hashing to ensure same user/session always gets same variant.
        
        Args:
            user_or_session_id: User instance or session ID string
        
        Returns:
            'A' or 'B'
        """
        # Generate consistent identifier
        if isinstance(user_or_session_id, User):
            identifier = f"{self.id}_{user_or_session_id.id}"
        else:
            identifier = f"{self.id}_{user_or_session_id}"
        
        # Use hash for consistent assignment
        hash_value = int(hashlib.md5(identifier.encode()).hexdigest(), 16)
        percentage = hash_value % 100
        
        # Assign based on traffic split
        if percentage < self.traffic_split:
            return "B"
        else:
            return "A"


class UserVariantAssignment(models.Model):
    """
    Model to track which variant each user/session was assigned to.
    
    This ensures consistent assignment and allows for analysis.
    """
    
    test = models.ForeignKey(
        ABTest,
        on_delete=models.CASCADE,
        related_name="assignments",
        help_text="The A/B test this assignment belongs to",
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="ab_test_assignments",
        help_text="User assigned to this variant (null for anonymous users)",
    )
    session_id = models.CharField(
        max_length=255,
        db_index=True,
        help_text="Session ID for anonymous users",
    )
    
    variant = models.CharField(
        max_length=1,
        choices=[("A", "Variant A"), ("B", "Variant B")],
        help_text="Assigned variant",
    )
    
    # Tracking
    assigned_at = models.DateTimeField(auto_now_add=True, db_index=True)
    conversion_count = models.IntegerField(
        default=0,
        help_text="Number of conversions for this assignment",
    )
    last_conversion_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of last conversion",
    )
    
    class Meta:
        verbose_name = "User Variant Assignment"
        verbose_name_plural = "User Variant Assignments"
        ordering = ["-assigned_at"]
        unique_together = [
            ["test", "user"],
            ["test", "session_id"],
        ]
        indexes = [
            models.Index(fields=["test", "variant"]),
            models.Index(fields=["test", "user"]),
            models.Index(fields=["test", "session_id"]),
            models.Index(fields=["assigned_at"]),
        ]
        app_label = "ab_testing"
    
    def __str__(self):
        user_str = self.user.email if self.user else self.session_id[:20]
        return f"{self.test.name} - {user_str} - Variant {self.variant}"
    
    def record_conversion(self):
        """Record a conversion for this assignment."""
        self.conversion_count += 1
        self.last_conversion_at = timezone.now()
        self.save(update_fields=["conversion_count", "last_conversion_at"])
    
    @property
    def has_converted(self):
        """Check if this assignment has converted."""
        return self.conversion_count > 0

