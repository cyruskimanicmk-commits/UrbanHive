"""
Google Analytics 4 Measurement Protocol utility functions.
Handles event validation and forwarding to GA4.
"""
import requests
import json
from typing import Dict, Optional, Any, List
from django.conf import settings


def validate_event_name(event_name: str) -> bool:
    """
    Validate event name according to GA4 requirements.
    
    Event names must:
    - Be 40 characters or fewer
    - Start with a letter
    - Contain only letters, numbers, and underscores
    - Not start with 'google_' or 'firebase_'
    """
    if not event_name:
        return False
    
    if len(event_name) > 40:
        return False
    
    if not event_name[0].isalpha():
        return False
    
    if not all(c.isalnum() or c == '_' for c in event_name):
        return False
    
    if event_name.startswith('google_') or event_name.startswith('firebase_'):
        return False
    
    return True


def validate_parameter_name(param_name: str) -> bool:
    """
    Validate parameter name according to GA4 requirements.
    
    Parameter names must:
    - Be 40 characters or fewer
    - Start with a letter
    - Contain only letters, numbers, and underscores
    - Not be reserved parameter names
    """
    if not param_name:
        return False
    
    reserved_params = [
        'engagement_time_msec',
        'session_id',
        'page_location',
        'page_title',
        'page_referrer',
    ]
    
    if param_name in reserved_params:
        # These are allowed but handled differently
        pass
    
    if len(param_name) > 40:
        return False
    
    if not param_name[0].isalpha():
        return False
    
    if not all(c.isalnum() or c == '_' for c in param_name):
        return False
    
    return True


def send_event_to_ga4(
    measurement_id: str,
    api_secret: str,
    client_id: str,
    event_name: str,
    event_params: Optional[Dict[str, Any]] = None,
    user_id: Optional[str] = None,
    user_properties: Optional[Dict[str, Any]] = None,
    timestamp_micros: Optional[int] = None,
    debug_mode: bool = False,
) -> Dict[str, Any]:
    """
    Send event to Google Analytics 4 Measurement Protocol.
    
    Args:
        measurement_id: GA4 Measurement ID (G-XXXXXXXXXX)
        api_secret: GA4 API Secret
        client_id: Client ID (required for user identification)
        event_name: Name of the event
        event_params: Event parameters (optional)
        user_id: User ID (optional, for logged-in users)
        user_properties: User properties (optional)
        timestamp_micros: Event timestamp in microseconds (optional)
        debug_mode: Enable debug mode for validation
    
    Returns:
        Dictionary with success status and response data
    """
    # Validate event name
    if not validate_event_name(event_name):
        return {
            "success": False,
            "error": f"Invalid event name: {event_name}. Must start with letter, max 40 chars, alphanumeric and underscores only.",
        }
    
    # Build the URL
    base_url = "https://www.google-analytics.com"
    if debug_mode:
        base_url = "https://www.google-analytics.com/debug"
    
    url = f"{base_url}/mp/collect"
    
    # Build event payload
    event_payload = {
        "name": event_name,
    }
    
    if event_params:
        # Validate parameter names
        validated_params = {}
        for param_name, param_value in event_params.items():
            if validate_parameter_name(param_name):
                # GA4 requires string values for most parameters
                if isinstance(param_value, (int, float)):
                    validated_params[param_name] = str(param_value)
                elif isinstance(param_value, bool):
                    validated_params[param_name] = str(param_value).lower()
                elif isinstance(param_value, str):
                    validated_params[param_name] = param_value
                else:
                    validated_params[param_name] = str(param_value)
            else:
                # Skip invalid parameter names
                continue
        
        if validated_params:
            event_payload["params"] = validated_params
    
    # Build request payload
    payload = {
        "client_id": client_id,
        "events": [event_payload],
    }
    
    if user_id:
        payload["user_id"] = user_id
    
    if user_properties:
        # Convert user properties to GA4 format
        ga4_user_properties = {}
        for prop_name, prop_value in user_properties.items():
            if validate_parameter_name(prop_name):
                ga4_user_properties[prop_name] = {"value": str(prop_value)}
        
        if ga4_user_properties:
            payload["user_properties"] = ga4_user_properties
    
    if timestamp_micros:
        payload["timestamp_micros"] = timestamp_micros
    
    # Build query parameters
    params = {
        "measurement_id": measurement_id,
        "api_secret": api_secret,
    }
    
    # Send request to GA4
    try:
        response = requests.post(
            url,
            json=payload,
            params=params,
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        
        # GA4 Measurement Protocol returns 204 No Content on success
        if response.status_code == 204:
            return {
                "success": True,
                "message": "Event sent to GA4 successfully",
                "status_code": response.status_code,
            }
        elif response.status_code == 200 and debug_mode:
            # Debug mode returns validation results
            return {
                "success": True,
                "message": "Event validated (debug mode)",
                "response": response.json() if response.text else {},
                "status_code": response.status_code,
            }
        else:
            return {
                "success": False,
                "error": f"GA4 API returned status {response.status_code}",
                "response": response.text if response.text else "",
                "status_code": response.status_code,
            }
    
    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "error": str(e),
            "status_code": None,
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "status_code": None,
        }


def send_batch_events_to_ga4(
    measurement_id: str,
    api_secret: str,
    client_id: str,
    events: List[Dict[str, Any]],
    user_id: Optional[str] = None,
    user_properties: Optional[Dict[str, Any]] = None,
    debug_mode: bool = False,
) -> Dict[str, Any]:
    """
    Send multiple events to GA4 in a single request.
    
    Args:
        measurement_id: GA4 Measurement ID
        api_secret: GA4 API Secret
        client_id: Client ID
        events: List of event dictionaries with 'name' and 'params' keys
        user_id: User ID (optional)
        user_properties: User properties (optional)
        debug_mode: Enable debug mode
    
    Returns:
        Dictionary with success status and response data
    """
    # Build the URL
    base_url = "https://www.google-analytics.com"
    if debug_mode:
        base_url = "https://www.google-analytics.com/debug"
    
    url = f"{base_url}/mp/collect"
    
    # Validate and format events
    formatted_events = []
    for event in events:
        event_name = event.get("name")
        if not event_name or not validate_event_name(event_name):
            continue
        
        event_payload = {"name": event_name}
        
        if "params" in event and event["params"]:
            validated_params = {}
            for param_name, param_value in event["params"].items():
                if validate_parameter_name(param_name):
                    validated_params[param_name] = str(param_value)
            
            if validated_params:
                event_payload["params"] = validated_params
        
        formatted_events.append(event_payload)
    
    if not formatted_events:
        return {
            "success": False,
            "error": "No valid events to send",
        }
    
    # Build request payload
    payload = {
        "client_id": client_id,
        "events": formatted_events,
    }
    
    if user_id:
        payload["user_id"] = user_id
    
    if user_properties:
        ga4_user_properties = {}
        for prop_name, prop_value in user_properties.items():
            if validate_parameter_name(prop_name):
                ga4_user_properties[prop_name] = {"value": str(prop_value)}
        
        if ga4_user_properties:
            payload["user_properties"] = ga4_user_properties
    
    # Build query parameters
    params = {
        "measurement_id": measurement_id,
        "api_secret": api_secret,
    }
    
    # Send request
    try:
        response = requests.post(
            url,
            json=payload,
            params=params,
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        
        if response.status_code == 204:
            return {
                "success": True,
                "message": f"{len(formatted_events)} events sent to GA4 successfully",
                "status_code": response.status_code,
            }
        elif response.status_code == 200 and debug_mode:
            return {
                "success": True,
                "message": f"{len(formatted_events)} events validated (debug mode)",
                "response": response.json() if response.text else {},
                "status_code": response.status_code,
            }
        else:
            return {
                "success": False,
                "error": f"GA4 API returned status {response.status_code}",
                "response": response.text if response.text else "",
                "status_code": response.status_code,
            }
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "status_code": None,
        }

