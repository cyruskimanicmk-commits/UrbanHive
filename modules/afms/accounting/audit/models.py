"""
Audit logging models for tracking API requests and responses.
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


class AuditLog(models.Model):
    """
    Model for logging API requests and responses.
    
    Stores comprehensive audit trail of all API interactions including:
    - User identification (authenticated or anonymous)
    - Request details (method, endpoint, IP, user agent)
    - Response details (status code, response time)
    - Request/response payloads (optional, configurable)
    """
    
    # User identification
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
        help_text="User who made the request (null for anonymous users)",
    )
    user_id = models.IntegerField(
        null=True,
        blank=True,
        db_index=True,
        help_text="User ID (stored separately for indexing and anonymization)",
    )
    
    # Request details
    request_method = models.CharField(
        max_length=10,
        db_index=True,
        help_text="HTTP method (GET, POST, PUT, DELETE, etc.)",
    )
    request_path = models.CharField(
        max_length=500,
        db_index=True,
        help_text="API endpoint path",
    )
    request_query_string = models.TextField(
        blank=True,
        help_text="Query string parameters",
    )
    request_ip = models.GenericIPAddressField(
        null=True,
        blank=True,
        db_index=True,
        help_text="IP address of the requester",
    )
    request_user_agent = models.TextField(
        blank=True,
        help_text="User agent string from the request",
    )
    
    # Response details
    response_status_code = models.IntegerField(
        db_index=True,
        help_text="HTTP status code of the response",
    )
    response_time_ms = models.FloatField(
        null=True,
        blank=True,
        help_text="Response time in milliseconds",
    )
    
    # Request/response payloads (optional, for sensitive data filtering)
    request_body = models.JSONField(
        null=True,
        blank=True,
        help_text="Request body (filtered for sensitive data)",
    )
    response_body = models.TextField(
        blank=True,
        help_text="Response body (truncated if too long)",
    )
    
    # Additional metadata
    error_message = models.TextField(
        blank=True,
        help_text="Error message if request failed",
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional metadata about the request",
    )
    
    # Timestamps
    timestamp = models.DateTimeField(
        default=timezone.now,
        db_index=True,
        help_text="When the request was made",
    )
    
    class Meta:
        verbose_name = "Audit Log"
        verbose_name_plural = "Audit Logs"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["-timestamp"]),
            models.Index(fields=["user_id", "-timestamp"]),
            models.Index(fields=["request_method", "-timestamp"]),
            models.Index(fields=["request_path", "-timestamp"]),
            models.Index(fields=["response_status_code", "-timestamp"]),
            models.Index(fields=["request_ip", "-timestamp"]),
            models.Index(fields=["timestamp", "user_id"]),
        ]
    
    def __str__(self):
        user_str = f"User {self.user_id}" if self.user_id else "Anonymous"
        return f"{self.request_method} {self.request_path} - {user_str} ({self.response_status_code}) - {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
    
    @property
    def is_error(self):
        """Check if the request resulted in an error (4xx or 5xx status code)."""
        return 400 <= self.response_status_code < 600
    
    @property
    def is_success(self):
        """Check if the request was successful (2xx status code)."""
        return 200 <= self.response_status_code < 300
    
    @property
    def duration_display(self):
        """Display response time in human-readable format."""
        if self.response_time_ms is None:
            return "N/A"
        if self.response_time_ms < 1000:
            return f"{self.response_time_ms:.0f}ms"
        return f"{self.response_time_ms / 1000:.2f}s"

