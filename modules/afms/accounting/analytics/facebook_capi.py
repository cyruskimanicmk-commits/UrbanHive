"""
Facebook Conversions API (CAPI) utility functions.
Handles PII hashing and forwarding events to Facebook.
"""
import hashlib
import re
import requests
import json
from typing import Dict, Optional, Any
from django.conf import settings


def hash_pii(value: str) -> str:
    """
    Hash PII data using SHA256 as required by Facebook CAPI.
    
    Args:
        value: The PII value to hash (email, phone, etc.)
    
    Returns:
        Lowercase hexadecimal hash string
    """
    if not value:
        return ""
    
    # Normalize the value (lowercase and strip whitespace)
    normalized = value.lower().strip()
    
    # Hash using SHA256
    hashed = hashlib.sha256(normalized.encode('utf-8')).hexdigest()
    
    return hashed


def normalize_email(email: str) -> Optional[str]:
    """
    Normalize email address before hashing.
    Facebook requires emails to be lowercase and trimmed.
    
    Args:
        email: Email address to normalize
    
    Returns:
        Normalized email or None if invalid
    """
    if not email:
        return None
    
    email = email.lower().strip()
    
    # Basic email validation
    if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
        return None
    
    return email


def normalize_phone(phone: str) -> Optional[str]:
    """
    Normalize phone number before hashing.
    Removes all non-digit characters except leading +.
    
    Args:
        phone: Phone number to normalize
    
    Returns:
        Normalized phone number or None if invalid
    """
    if not phone:
        return None
    
    # Remove all non-digit characters except +
    cleaned = re.sub(r'[^\d+]', '', phone.strip())
    
    # Remove + if it's not at the start
    if '+' in cleaned and not cleaned.startswith('+'):
        cleaned = cleaned.replace('+', '')
    
    # Must have at least 7 digits
    digits = re.sub(r'[^\d]', '', cleaned)
    if len(digits) < 7:
        return None
    
    return cleaned


def prepare_user_data(user_data: Dict[str, Any]) -> Dict[str, str]:
    """
    Prepare user data for Facebook CAPI by hashing PII.
    
    Args:
        user_data: Dictionary containing user PII (email, phone, etc.)
    
    Returns:
        Dictionary with hashed PII values
    """
    prepared = {}
    
    # Hash email
    if 'email' in user_data and user_data['email']:
        normalized_email = normalize_email(user_data['email'])
        if normalized_email:
            prepared['em'] = hash_pii(normalized_email)
    
    # Hash phone
    if 'phone' in user_data and user_data['phone']:
        normalized_phone = normalize_phone(user_data['phone'])
        if normalized_phone:
            prepared['ph'] = hash_pii(normalized_phone)
    
    # Hash first name
    if 'first_name' in user_data and user_data['first_name']:
        prepared['fn'] = hash_pii(user_data['first_name'].lower().strip())
    
    # Hash last name
    if 'last_name' in user_data and user_data['last_name']:
        prepared['ln'] = hash_pii(user_data['last_name'].lower().strip())
    
    # Hash city
    if 'city' in user_data and user_data['city']:
        prepared['ct'] = hash_pii(user_data['city'].lower().strip())
    
    # Hash state
    if 'state' in user_data and user_data['state']:
        prepared['st'] = hash_pii(user_data['state'].lower().strip())
    
    # Hash zip code
    if 'zip_code' in user_data and user_data['zip_code']:
        prepared['zp'] = hash_pii(str(user_data['zip_code']).strip())
    
    # Hash country
    if 'country' in user_data and user_data['country']:
        prepared['country'] = hash_pii(user_data['country'].lower().strip())
    
    # Client IP address (not hashed, but recommended)
    if 'client_ip_address' in user_data:
        prepared['client_ip_address'] = user_data['client_ip_address']
    
    # Client user agent (not hashed)
    if 'client_user_agent' in user_data:
        prepared['client_user_agent'] = user_data['client_user_agent']
    
    # Facebook click ID (fbc) - not hashed
    if 'fbc' in user_data:
        prepared['fbc'] = user_data['fbc']
    
    # Facebook browser ID (fbp) - not hashed
    if 'fbp' in user_data:
        prepared['fbp'] = user_data['fbp']
    
    return prepared


def send_event_to_facebook(
    pixel_id: str,
    access_token: str,
    event_name: str,
    event_time: int,
    user_data: Dict[str, str],
    custom_data: Optional[Dict[str, Any]] = None,
    event_source_url: Optional[str] = None,
    action_source: str = "website",
    test_event_code: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Send event to Facebook Conversions API.
    
    Args:
        pixel_id: Facebook Pixel ID
        access_token: Facebook Access Token
        event_name: Name of the event (e.g., 'Purchase', 'Lead', 'PageView')
        event_time: Unix timestamp in seconds
        user_data: Prepared user data with hashed PII
        custom_data: Optional custom event data
        event_source_url: URL where the event occurred
        action_source: Source of the action (website, email, app, phone_call, etc.)
        test_event_code: Optional test event code for testing
    
    Returns:
        Response from Facebook API
    """
    url = f"https://graph.facebook.com/v18.0/{pixel_id}/events"
    
    # Build event data
    event_data = {
        "event_name": event_name,
        "event_time": event_time,
        "action_source": action_source,
        "user_data": user_data,
    }
    
    if event_source_url:
        event_data["event_source_url"] = event_source_url
    
    if custom_data:
        event_data["custom_data"] = custom_data
    
    # Build request payload
    payload = {
        "data": [event_data],
        "access_token": access_token,
    }
    
    if test_event_code:
        payload["test_event_code"] = test_event_code
    
    # Send request to Facebook
    try:
        response = requests.post(
            url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        response.raise_for_status()
        
        return {
            "success": True,
            "response": response.json(),
            "status_code": response.status_code,
        }
    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "error": str(e),
            "status_code": getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None,
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "status_code": None,
        }

