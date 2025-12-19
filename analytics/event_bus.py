import time
from typing import Any, Dict, Optional
from django.conf import settings
from django.utils import timezone
from analytics.models import Event
from analytics.ga4_measurement import send_event_to_ga4
from analytics.facebook_capi import prepare_user_data, send_event_to_facebook


def track_event(
    event_name: str,
    *,
    session_id: Optional[str] = None,
    user_id: Optional[int] = None,
    client_user_id: Optional[str] = None,
    event_properties: Optional[Dict[str, Any]] = None,
    pii: Optional[Dict[str, Any]] = None,
    event_source_url: Optional[str] = None,
) -> None:
    """Record an analytics event and forward to server-side integrations.

    - Persists to `analytics.Event`
    - Sends to GA4 Measurement Protocol (if configured)
    - Sends to Facebook CAPI (if configured)
    - Google Ads conversions should be invoked from business transitions (e.g., lead converted)
    """
    props = event_properties.copy() if event_properties else {}
    if client_user_id:
        props["client_user_id"] = client_user_id
    now = timezone.now()

    # Persist locally
    Event.objects.create(
        session_id=session_id or client_user_id or "",
        event_name=event_name,
        user_id=user_id,
        event_properties=props,
        timestamp=now,
    )

    # GA4
    try:
        measurement_id = getattr(settings, "GA4_MEASUREMENT_ID", None)
        api_secret = getattr(settings, "GA4_API_SECRET", None)
        if measurement_id and api_secret and (client_user_id or session_id):
            send_event_to_ga4(
                measurement_id=measurement_id,
                api_secret=api_secret,
                client_id=client_user_id or session_id or "unknown",
                event_name=event_name,
                event_params=props,
                user_id=str(user_id) if user_id else None,
            )
    except Exception:
        pass

    # Facebook CAPI
    try:
        pixel_id = getattr(settings, "FACEBOOK_PIXEL_ID", None)
        access_token = getattr(settings, "FACEBOOK_ACCESS_TOKEN", None)
        if pixel_id and access_token:
            user_data = prepare_user_data(pii or {})
            if client_user_id:
                user_data.setdefault("client_user_id", client_user_id)
            send_event_to_facebook(
                pixel_id=pixel_id,
                access_token=access_token,
                event_name=event_name,
                event_time=int(time.time()),
                user_data=user_data,
                custom_data=props or None,
                event_source_url=event_source_url,
                action_source="website",
            )
    except Exception:
        pass


