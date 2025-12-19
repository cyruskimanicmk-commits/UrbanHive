"""
Webhook utility functions for HubSpot and other CRM integrations.
"""
import hmac
import hashlib
import json
from typing import Dict, Any, Optional


def verify_hubspot_signature(
    signature: str,
    secret: str,
    request_body: bytes,
) -> bool:
    """
    Verify HubSpot webhook signature using HMAC SHA-256.
    
    HubSpot sends webhooks with an X-HubSpot-Signature-v3 header containing
    the HMAC SHA-256 signature of the request body.
    
    Args:
        signature: Signature from X-HubSpot-Signature-v3 header
        secret: Webhook secret key
        request_body: Raw request body bytes
    
    Returns:
        True if signature is valid, False otherwise
    """
    if not signature or not secret:
        return False
    
    try:
        # HubSpot uses HMAC SHA-256
        expected_signature = hmac.new(
            secret.encode('utf-8'),
            request_body,
            hashlib.sha256
        ).hexdigest()
        
        # Use constant-time comparison to prevent timing attacks
        return hmac.compare_digest(signature, expected_signature)
    except Exception:
        return False


def extract_hubspot_contact_data(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract contact/lead data from HubSpot webhook payload.
    
    HubSpot webhooks can contain:
    - contact.create
    - contact.propertyChange
    - contact.deletion
    - contact.associationChange
    
    Args:
        payload: HubSpot webhook payload
    
    Returns:
        Dictionary with extracted contact data
    """
    extracted = {}
    
    # Check for different HubSpot webhook formats
    if "subscriptionType" in payload and "properties" in payload:
        # Format: contact.propertyChange
        properties = payload.get("properties", {})
        
        # Extract common contact fields
        if "email" in properties:
            extracted["email"] = properties["email"]["value"]
        if "firstname" in properties:
            extracted["first_name"] = properties["firstname"]["value"]
        if "lastname" in properties:
            extracted["last_name"] = properties["lastname"]["value"]
        if "phone" in properties:
            extracted["phone"] = properties["phone"]["value"]
        if "company" in properties:
            extracted["company_name"] = properties["company"]["value"]
        
        # Extract object ID
        extracted["hubspot_contact_id"] = payload.get("objectId")
        
        # Extract subscription type
        extracted["event_type"] = payload.get("subscriptionType")
        
    elif "objectId" in payload:
        # Format: contact.create or contact.deletion
        extracted["hubspot_contact_id"] = payload.get("objectId")
        extracted["event_type"] = payload.get("subscriptionType", "contact.create")
        
        # Try to get properties from additional data
        if "properties" in payload:
            properties = payload.get("properties", {})
            if isinstance(properties, dict):
                for key, value in properties.items():
                    if isinstance(value, dict) and "value" in value:
                        if key == "email":
                            extracted["email"] = value["value"]
                        elif key == "firstname":
                            extracted["first_name"] = value["value"]
                        elif key == "lastname":
                            extracted["last_name"] = value["value"]
                        elif key == "phone":
                            extracted["phone"] = value["value"]
    
    # Combine first and last name if available
    if "first_name" in extracted and "last_name" in extracted:
        extracted["name"] = f"{extracted['first_name']} {extracted['last_name']}".strip()
    elif "first_name" in extracted:
        extracted["name"] = extracted["first_name"]
    elif "last_name" in extracted:
        extracted["name"] = extracted["last_name"]
    
    return extracted


def map_hubspot_lead_status(hubspot_stage: Optional[str]) -> str:
    """
    Map HubSpot lifecycle stage to our lead status.
    
    Args:
        hubspot_stage: HubSpot lifecycle stage
    
    Returns:
        Mapped lead status
    """
    if not hubspot_stage:
        return "new"
    
    stage_mapping = {
        "subscriber": "new",
        "lead": "new",
        "marketingqualifiedlead": "qualified",
        "salesqualifiedlead": "qualified",
        "opportunity": "qualified",
        "customer": "converted",
        "evangelist": "converted",
        "other": "new",
    }
    
    # Normalize stage name (lowercase, remove spaces)
    normalized_stage = hubspot_stage.lower().replace(" ", "")
    
    return stage_mapping.get(normalized_stage, "new")


def get_client_ip(request) -> str:
    """Extract client IP address from request."""
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")

