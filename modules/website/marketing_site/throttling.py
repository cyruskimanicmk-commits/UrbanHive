"""
Custom throttling classes for rate limiting API endpoints.
"""
from rest_framework.throttling import UserRateThrottle, AnonRateThrottle, ScopedRateThrottle
from django.conf import settings


class AuthRateThrottle(UserRateThrottle):
    """
    Throttle for authentication endpoints (login, register).
    More restrictive to prevent brute force attacks.
    """
    scope = "auth"


class AnonAuthRateThrottle(AnonRateThrottle):
    """
    Throttle for anonymous authentication endpoints.
    Very restrictive for IP-based rate limiting.
    """
    scope = "auth"


class ConsentRateThrottle(UserRateThrottle):
    """
    Throttle for consent management endpoints.
    Moderate rate limit for authenticated users.
    """
    scope = "consent"


class AnonConsentRateThrottle(AnonRateThrottle):
    """
    Throttle for anonymous consent endpoints.
    Moderate rate limit for IP-based tracking.
    """
    scope = "consent"


class AnalyticsRateThrottle(UserRateThrottle):
    """
    Throttle for analytics endpoints (Facebook CAPI, GA4).
    Higher rate limit for event tracking.
    """
    scope = "analytics"


class AnonAnalyticsRateThrottle(AnonRateThrottle):
    """
    Throttle for anonymous analytics endpoints.
    Higher rate limit for event tracking from browsers.
    """
    scope = "analytics"


class DashboardRateThrottle(UserRateThrottle):
    """
    Throttle for dashboard/metrics endpoints.
    Moderate rate limit for dashboard queries.
    """
    scope = "dashboard"


class WebhookRateThrottle(ScopedRateThrottle):
    """
    Throttle for webhook endpoints.
    Higher rate limit for webhook receivers.
    """
    scope = "webhook"


class BurstRateThrottle(UserRateThrottle):
    """
    Throttle for burst requests (short time window).
    Prevents sudden spikes in requests.
    """
    scope = "burst"


class AnonBurstRateThrottle(AnonRateThrottle):
    """
    Throttle for anonymous burst requests.
    Prevents sudden spikes from single IPs.
    """
    scope = "burst"


class LeadsRateThrottle(UserRateThrottle):
    """Limit Site→Ops lead submissions."""
    scope = "leads"


class KYCRateThrottle(UserRateThrottle):
    """Limit Site→Ops KYC submissions."""
    scope = "kyc"


class WebhookHighThroughput(AnonRateThrottle):
    """Higher limit for Ops→Site webhooks (parcel/payment)."""
    scope = "webhook_high"
