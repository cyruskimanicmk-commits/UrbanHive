"""
Webhook receiver views for CRM integrations.
"""
import json
import os
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from marketing_site.throttling import WebhookRateThrottle
from .models import Lead, Company, WebhookLog
from .webhook_utils import (
    verify_hubspot_signature,
    extract_hubspot_contact_data,
    map_hubspot_lead_status,
    get_client_ip,
)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([WebhookRateThrottle])
def hubspot_webhook(request):
    """
    HubSpot webhook receiver endpoint.
    
    POST /api/webhooks/hubspot/
    
    Verifies webhook signature, logs the request, and updates lead records.
    """
    # Get HubSpot webhook secret from environment
    webhook_secret = os.getenv("HUBSPOT_WEBHOOK_SECRET", "")
    
    # Get raw request body for signature verification
    request_body = request.body
    
    # Get signature from header
    signature = request.META.get("HTTP_X_HUBSPOT_SIGNATURE_V3", "")
    
    # Verify signature if secret is configured
    signature_valid = True
    if webhook_secret:
        signature_valid = verify_hubspot_signature(
            signature=signature,
            secret=webhook_secret,
            request_body=request_body,
        )
        
        if not signature_valid:
            # Log invalid signature attempt
            WebhookLog.objects.create(
                source="hubspot",
                event_type="signature_verification_failed",
                payload={},
                signature=signature,
                signature_valid=False,
                ip_address=get_client_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
                processed=False,
                error_message="Invalid webhook signature",
            )
            
            return Response(
                {
                    "error": "Invalid webhook signature",
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )
    
    # Parse webhook payload
    try:
        payload = json.loads(request_body.decode('utf-8'))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        # Log invalid payload
        WebhookLog.objects.create(
            source="hubspot",
            event_type="parse_error",
            payload={"raw": request_body.decode('utf-8', errors='ignore')},
            signature=signature,
            signature_valid=signature_valid,
            ip_address=get_client_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
            processed=False,
            error_message=f"Failed to parse JSON: {str(e)}",
        )
        
        return Response(
            {
                "error": "Invalid JSON payload",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    
    # Extract event type
    event_type = payload.get("subscriptionType", "unknown")
    
    # Create webhook log entry
    webhook_log = WebhookLog.objects.create(
        source="hubspot",
        event_type=event_type,
        payload=payload,
        signature=signature,
        signature_valid=signature_valid,
        ip_address=get_client_ip(request),
        user_agent=request.META.get("HTTP_USER_AGENT", ""),
        processed=False,
    )
    
    # Process the webhook based on event type
    try:
        lead = None
        
        if event_type in ["contact.create", "contact.propertyChange"]:
            # Extract contact data from payload
            contact_data = extract_hubspot_contact_data(payload)
            
            if contact_data.get("email") or contact_data.get("hubspot_contact_id"):
                # Try to find existing lead by email or HubSpot ID
                lead = None
                
                if contact_data.get("email"):
                    lead = Lead.all_objects.filter(email=contact_data["email"]).first()
                
                if not lead and contact_data.get("hubspot_contact_id"):
                    lead = Lead.all_objects.filter(
                        hubspot_contact_id=contact_data["hubspot_contact_id"]
                    ).first()
                
                # Create or update lead
                if lead:
                    # Update existing lead
                    if "name" in contact_data and contact_data["name"]:
                        lead.name = contact_data["name"]
                    if "phone" in contact_data and contact_data["phone"]:
                        lead.phone = contact_data["phone"]
                    if "hubspot_contact_id" in contact_data:
                        lead.hubspot_contact_id = contact_data["hubspot_contact_id"]
                    
                    # Update status if provided
                    hubspot_stage = payload.get("properties", {}).get("lifecyclestage", {}).get("value")
                    if hubspot_stage:
                        lead.status = map_hubspot_lead_status(hubspot_stage)
                    
                    # Update notes if provided
                    if "notes" in contact_data:
                        if lead.notes:
                            lead.notes += f"\n\n[HubSpot Update] {contact_data['notes']}"
                        else:
                            lead.notes = f"[HubSpot Update] {contact_data['notes']}"
                    
                    lead.save()
                else:
                    # Create new lead
                    if contact_data.get("email"):
                        lead = Lead.objects.create(
                            name=contact_data.get("name", "Unknown"),
                            email=contact_data["email"],
                            phone=contact_data.get("phone", ""),
                            hubspot_contact_id=contact_data.get("hubspot_contact_id", ""),
                            lead_source="partner",  # Assuming HubSpot leads come from partner sources
                            status=map_hubspot_lead_status(
                                payload.get("properties", {}).get("lifecyclestage", {}).get("value")
                            ),
                            notes=f"[Created from HubSpot webhook] {event_type}",
                        )
        
        elif event_type == "contact.deletion":
            # Handle contact deletion (soft delete the lead)
            contact_id = payload.get("objectId")
            if contact_id:
                lead = Lead.all_objects.filter(hubspot_contact_id=contact_id).first()
                if lead:
                    lead.soft_delete()
        
        # Update webhook log
        webhook_log.processed = True
        if lead:
            webhook_log.lead_updated = lead
        webhook_log.save()
        
        return Response(
            {
                "success": True,
                "message": f"Webhook processed successfully: {event_type}",
                "lead_id": lead.id if lead else None,
                "event_type": event_type,
            },
            status=status.HTTP_200_OK,
        )
    
    except Exception as e:
        # Log processing error
        webhook_log.processed = False
        webhook_log.error_message = str(e)
        webhook_log.save()
        
        return Response(
            {
                "success": False,
                "error": "Failed to process webhook",
                "details": str(e),
                "event_type": event_type,
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

