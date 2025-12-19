from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid

User = get_user_model()


class Event(models.Model):
    """Model for tracking website events (page views, clicks, conversions)."""
    
    EVENT_TYPE_CHOICES = [
        ("page_view", "Page View"),
        ("click", "Click"),
        ("conversion", "Conversion"),
        ("form_submit", "Form Submit"),
        ("download", "Download"),
        ("video_play", "Video Play"),
        ("video_complete", "Video Complete"),
        ("scroll", "Scroll"),
        ("exit", "Exit"),
        ("error", "Error"),
        ("custom", "Custom"),
    ]
    
    # Core required fields
    session_id = models.CharField(
        max_length=255,
        db_index=True,
        help_text="Unique session identifier for tracking user sessions",
    )
    event_name = models.CharField(
        max_length=255,
        db_index=True,
        help_text="Name of the event (e.g., 'button_click', 'form_submit')",
    )
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="events",
        help_text="User who triggered the event (null for anonymous users)",
    )
    event_properties = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional properties/data associated with the event",
    )
    timestamp = models.DateTimeField(
        default=timezone.now,
        db_index=True,
        help_text="When the event occurred",
    )
    
    # Additional tracking fields
    event_type = models.CharField(
        max_length=50,
        choices=EVENT_TYPE_CHOICES,
        default="custom",
        db_index=True,
        help_text="Category/type of the event",
    )
    url = models.URLField(
        blank=True,
        max_length=2048,
        help_text="URL where the event occurred",
    )
    path = models.CharField(
        max_length=500,
        blank=True,
        db_index=True,
        help_text="Page path (e.g., '/products/item-1')",
    )
    referrer = models.URLField(
        blank=True,
        null=True,
        max_length=2048,
        help_text="Referrer URL if applicable",
    )
    user_agent = models.TextField(
        blank=True,
        help_text="User agent string from the browser/device",
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP address from which the event originated",
    )
    device_type = models.CharField(
        max_length=50,
        blank=True,
        choices=[
            ("desktop", "Desktop"),
            ("mobile", "Mobile"),
            ("tablet", "Tablet"),
            ("other", "Other"),
        ],
        help_text="Type of device used",
    )
    browser = models.CharField(
        max_length=100,
        blank=True,
        help_text="Browser name",
    )
    os = models.CharField(
        max_length=100,
        blank=True,
        help_text="Operating system",
    )
    
    class Meta:
        verbose_name = "Event"
        verbose_name_plural = "Events"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["session_id", "-timestamp"]),
            models.Index(fields=["user", "-timestamp"]),
            models.Index(fields=["event_type", "-timestamp"]),
            models.Index(fields=["event_name", "-timestamp"]),
            models.Index(fields=["timestamp"]),
            models.Index(fields=["session_id", "event_type", "-timestamp"]),
        ]
    
    def __str__(self):
        user_str = self.user.email if self.user else "Anonymous"
        return f"{self.event_name} - {user_str} ({self.timestamp.strftime('%Y-%m-%d %H:%M')})"
    
    @classmethod
    def track_event(
        cls,
        session_id,
        event_name,
        event_type="custom",
        user=None,
        event_properties=None,
        url=None,
        path=None,
        referrer=None,
        user_agent=None,
        ip_address=None,
        device_type=None,
        browser=None,
        os=None,
        timestamp=None,
    ):
        """
        Helper method to track an event.
        
        Args:
            session_id: Session identifier
            event_name: Name of the event
            event_type: Type of event (default: 'custom')
            user: User instance (optional)
            event_properties: Dictionary of additional properties
            url: Full URL where event occurred
            path: Page path
            referrer: Referrer URL
            user_agent: User agent string
            ip_address: IP address
            device_type: Type of device
            browser: Browser name
            os: Operating system
            timestamp: Event timestamp (defaults to now)
        
        Returns:
            Event instance
        """
        return cls.objects.create(
            session_id=session_id,
            event_name=event_name,
            event_type=event_type,
            user=user,
            event_properties=event_properties or {},
            url=url,
            path=path,
            referrer=referrer,
            user_agent=user_agent or "",
            ip_address=ip_address,
            device_type=device_type,
            browser=browser,
            os=os,
            timestamp=timestamp or timezone.now(),
        )
    
    @classmethod
    def track_page_view(
        cls,
        session_id,
        url,
        path,
        user=None,
        referrer=None,
        user_agent=None,
        ip_address=None,
        device_type=None,
        browser=None,
        os=None,
        **kwargs
    ):
        """
        Helper method to track page views.
        
        Returns:
            Event instance
        """
        return cls.track_event(
            session_id=session_id,
            event_name="page_view",
            event_type="page_view",
            user=user,
            url=url,
            path=path,
            referrer=referrer,
            user_agent=user_agent,
            ip_address=ip_address,
            device_type=device_type,
            browser=browser,
            os=os,
            event_properties=kwargs,
        )
    
    @classmethod
    def track_click(
        cls,
        session_id,
        element_name,
        url=None,
        path=None,
        user=None,
        user_agent=None,
        ip_address=None,
        **kwargs
    ):
        """
        Helper method to track clicks.
        
        Args:
            session_id: Session identifier
            element_name: Name/ID of the clicked element
            url: URL where click occurred
            path: Page path
            user: User instance (optional)
            **kwargs: Additional event properties
        
        Returns:
            Event instance
        """
        event_properties = {"element": element_name, **kwargs}
        return cls.track_event(
            session_id=session_id,
            event_name=f"click_{element_name}",
            event_type="click",
            user=user,
            url=url,
            path=path,
            user_agent=user_agent,
            ip_address=ip_address,
            event_properties=event_properties,
        )
    
    @classmethod
    def track_conversion(
        cls,
        session_id,
        conversion_name,
        conversion_value=None,
        user=None,
        url=None,
        path=None,
        **kwargs
    ):
        """
        Helper method to track conversions.
        
        Args:
            session_id: Session identifier
            conversion_name: Name of the conversion event
            conversion_value: Value of the conversion (optional)
            user: User instance (optional)
            url: URL where conversion occurred
            path: Page path
            **kwargs: Additional event properties
        
        Returns:
            Event instance
        """
        event_properties = {"conversion_name": conversion_name, **kwargs}
        if conversion_value is not None:
            event_properties["conversion_value"] = conversion_value
        
        return cls.track_event(
            session_id=session_id,
            event_name=conversion_name,
            event_type="conversion",
            user=user,
            url=url,
            path=path,
            event_properties=event_properties,
        )
    
    @classmethod
    def get_events_by_session(cls, session_id, event_type=None):
        """
        Get all events for a specific session.
        
        Args:
            session_id: Session identifier
            event_type: Optional filter by event type
        
        Returns:
            QuerySet of Event instances
        """
        queryset = cls.objects.filter(session_id=session_id)
        if event_type:
            queryset = queryset.filter(event_type=event_type)
        return queryset.order_by("timestamp")
    
    @classmethod
    def get_user_events(cls, user, event_type=None, limit=None):
        """
        Get events for a specific user.
        
        Args:
            user: User instance
            event_type: Optional filter by event type
            limit: Optional limit on number of results
        
        Returns:
            QuerySet of Event instances
        """
        queryset = cls.objects.filter(user=user)
        if event_type:
            queryset = queryset.filter(event_type=event_type)
            queryset = queryset.order_by("-timestamp")
        if limit:
            queryset = queryset[:limit]
        return queryset


class DailyKPI(models.Model):
    """Model for storing daily aggregated KPIs."""
    
    date = models.DateField(unique=True, help_text="Date for which KPIs are calculated")
    total_leads = models.PositiveIntegerField(
        default=0,
        help_text="Total number of leads",
    )
    new_leads = models.PositiveIntegerField(
        default=0,
        help_text="Number of new leads created on this date",
    )
    conversions = models.PositiveIntegerField(
        default=0,
        help_text="Number of leads converted (status='converted')",
    )
    conversion_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Conversion rate as percentage",
    )
    total_consents = models.PositiveIntegerField(
        default=0,
        help_text="Total number of consent records",
    )
    granted_consents = models.PositiveIntegerField(
        default=0,
        help_text="Number of granted consents",
    )
    consent_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Consent rate as percentage (granted / total)",
    )
    active_users = models.PositiveIntegerField(
        default=0,
        help_text="Number of active users (consented users)",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Daily KPI"
        verbose_name_plural = "Daily KPIs"
        ordering = ["-date"]
        indexes = [
            models.Index(fields=["date"]),
            models.Index(fields=["-date"]),
        ]
    
    def __str__(self):
        return f"KPIs for {self.date.strftime('%Y-%m-%d')}"
    
    @property
    def conversion_percentage(self):
        """Return conversion rate as formatted percentage."""
        return f"{self.conversion_rate:.2f}%"
    
    @property
    def consent_percentage(self):
        """Return consent rate as formatted percentage."""
        return f"{self.consent_rate:.2f}%"
