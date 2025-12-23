"""
Segment API service for sending events.
"""
import logging
import os
import requests
from typing import Dict, Any, Optional, Tuple
from datetime import datetime
from django.utils import timezone

logger = logging.getLogger(__name__)


class SegmentService:
    """
    Service for sending events to Segment HTTP API.
    
    Segment API Documentation:
    https://segment.com/docs/connections/sources/catalog/libraries/server/http-api/
    """

    def __init__(
        self,
        write_key: Optional[str] = None,
        api_endpoint: Optional[str] = None,
    ):
        """
        Initialize Segment service.

        Args:
            write_key: Segment write key (from environment or parameter)
            api_endpoint: Segment API endpoint (default: https://api.segment.io/v1)
        """
        self.write_key = write_key or os.getenv("SEGMENT_WRITE_KEY", "")
        self.api_endpoint = api_endpoint or os.getenv(
            "SEGMENT_API_ENDPOINT", "https://api.segment.io/v1"
        )
        self.track_url = f"{self.api_endpoint}/track"
        self.identify_url = f"{self.api_endpoint}/identify"

    def _get_headers(self) -> Dict[str, str]:
        """
        Get headers for Segment API requests.
        
        Segment HTTP API uses Basic authentication with write_key as username
        and empty password, or you can pass it in the Authorization header.
        """
        import base64
        auth_string = f"{self.write_key}:"
        encoded_auth = base64.b64encode(auth_string.encode()).decode()
        return {
            "Content-Type": "application/json",
            "Authorization": f"Basic {encoded_auth}",
        }

    def track(
        self,
        user_id: Optional[str],
        event: str,
        properties: Optional[Dict[str, Any]] = None,
        anonymous_id: Optional[str] = None,
        timestamp: Optional[datetime] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Send a track event to Segment.

        Args:
            user_id: User ID (email or unique identifier)
            event: Event name (e.g., "Lead Created", "Lead Converted")
            properties: Event properties (dictionary)
            anonymous_id: Anonymous ID if user_id is not available
            timestamp: Event timestamp (default: now)
            context: Additional context (IP, user agent, etc.)

        Returns:
            True if successful, False otherwise
        """
        if not self.write_key:
            logger.warning("SEGMENT_WRITE_KEY not configured. Skipping Segment track.")
            return False

        if not user_id and not anonymous_id:
            logger.warning("Both user_id and anonymous_id are missing. Cannot send Segment event.")
            return False

        # Prepare event payload
        payload: Dict[str, Any] = {
            "event": event,
        }

        # Add user identification
        if user_id:
            payload["userId"] = str(user_id)
        if anonymous_id:
            payload["anonymousId"] = str(anonymous_id)

        # Add timestamp
        if timestamp:
            # Convert to ISO format timestamp
            payload["timestamp"] = timestamp.isoformat()
        else:
            payload["timestamp"] = timezone.now().isoformat()

        # Add properties
        if properties:
            payload["properties"] = properties

        # Add context
        if context:
            payload["context"] = context
        else:
            # Default context
            payload["context"] = {
                "library": {
                    "name": "django-marketing-site",
                    "version": "1.0.0",
                }
            }

        try:
            response = requests.post(
                self.track_url,
                json=payload,
                headers=self._get_headers(),
                timeout=10,
            )

            if response.status_code == 200:
                logger.info(f"Successfully sent Segment track event: {event} for user: {user_id}")
                return True
            else:
                logger.error(
                    f"Failed to send Segment track event: {event}. "
                    f"Status: {response.status_code}, Response: {response.text}"
                )
                return False

        except requests.exceptions.RequestException as e:
            logger.error(f"Error sending Segment track event: {str(e)}", exc_info=True)
            return False
        except Exception as e:
            logger.error(f"Unexpected error sending Segment track event: {str(e)}", exc_info=True)
            return False

    def identify(
        self,
        user_id: str,
        traits: Optional[Dict[str, Any]] = None,
        timestamp: Optional[datetime] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Send an identify event to Segment (user identification).

        Args:
            user_id: User ID (email or unique identifier)
            traits: User traits/properties (dictionary)
            timestamp: Event timestamp (default: now)
            context: Additional context

        Returns:
            True if successful, False otherwise
        """
        if not self.write_key:
            logger.warning("SEGMENT_WRITE_KEY not configured. Skipping Segment identify.")
            return False

        # Prepare identify payload
        payload: Dict[str, Any] = {
            "userId": str(user_id),
        }

        # Add timestamp
        if timestamp:
            payload["timestamp"] = timestamp.isoformat()
        else:
            payload["timestamp"] = timezone.now().isoformat()

        # Add traits
        if traits:
            payload["traits"] = traits

        # Add context
        if context:
            payload["context"] = context
        else:
            payload["context"] = {
                "library": {
                    "name": "django-marketing-site",
                    "version": "1.0.0",
                }
            }

        try:
            response = requests.post(
                self.identify_url,
                json=payload,
                headers=self._get_headers(),
                timeout=10,
            )

            if response.status_code == 200:
                logger.info(f"Successfully sent Segment identify event for user: {user_id}")
                return True
            else:
                logger.error(
                    f"Failed to send Segment identify event. "
                    f"Status: {response.status_code}, Response: {response.text}"
                )
                return False

        except requests.exceptions.RequestException as e:
            logger.error(f"Error sending Segment identify event: {str(e)}", exc_info=True)
            return False
        except Exception as e:
            logger.error(f"Unexpected error sending Segment identify event: {str(e)}", exc_info=True)
            return False

    def track_batch(
        self,
        events: list[Dict[str, Any]],
    ) -> Tuple[int, int]:
        """
        Send multiple track events in a batch.

        Args:
            events: List of event dictionaries, each containing:
                - user_id or anonymous_id
                - event: Event name
                - properties: Event properties
                - timestamp: Optional timestamp

        Returns:
            Tuple of (successful_count, failed_count)
        """
        successful = 0
        failed = 0

        for event_data in events:
            success = self.track(
                user_id=event_data.get("user_id"),
                event=event_data.get("event"),
                properties=event_data.get("properties"),
                anonymous_id=event_data.get("anonymous_id"),
                timestamp=event_data.get("timestamp"),
                context=event_data.get("context"),
            )

            if success:
                successful += 1
            else:
                failed += 1

        logger.info(f"Batch Segment track: {successful} successful, {failed} failed")
        return successful, failed

