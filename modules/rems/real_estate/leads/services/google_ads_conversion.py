"""
Function to send offline conversions from converted leads to Google Ads API.
"""
import logging
from typing import Optional
from django.utils import timezone
from django.db.models import Q
from real_estate.leads.models import Lead
from real_estate.leads.services.google_ads_service import GoogleAdsService

logger = logging.getLogger(__name__)


def send_conversion_to_google_ads(
    lead: Lead,
    conversion_value: Optional[float] = None,
    currency_code: str = "USD",
    order_id: Optional[str] = None,
) -> bool:
    """
    Send a single lead conversion to Google Ads API.

    Args:
        lead: Lead instance with status='converted' and valid GCLID
        conversion_value: Optional conversion value
        currency_code: Currency code (default: USD)
        order_id: Optional order ID for the conversion

    Returns:
        True if successful, False otherwise
    """
    # Validate lead
    if lead.status != "converted":
        logger.warning(f"Lead {lead.id} is not in 'converted' status. Skipping.")
        return False

    if not lead.gclid:
        logger.warning(f"Lead {lead.id} does not have GCLID. Skipping conversion upload.")
        return False

    # Check if already synced
    if lead.synced_to_google_ads:
        logger.info(f"Lead {lead.id} conversion already sent to Google Ads. Skipping.")
        return True

    # Initialize Google Ads service
    google_ads_service = GoogleAdsService()

    if not google_ads_service.client:
        error_msg = "Google Ads service not properly configured"
        logger.error(error_msg)
        lead.google_ads_conversion_error = error_msg
        lead.save(update_fields=["google_ads_conversion_error"])
        return False

    # Use conversion datetime (when lead was marked as converted or current time)
    conversion_datetime = lead.updated_at if lead.status == "converted" else timezone.now()

    # Upload conversion
    success, conversion_action_id, error_msg = google_ads_service.upload_click_conversion(
        gclid=lead.gclid,
        conversion_datetime=conversion_datetime,
        conversion_value=conversion_value,
        currency_code=currency_code,
        order_id=order_id or f"lead-{lead.id}",
    )

    if success:
        # Mark as synced
        lead.synced_to_google_ads = True
        lead.google_ads_converted_at = timezone.now()
        lead.google_ads_conversion_error = ""
        lead.save(
            update_fields=[
                "synced_to_google_ads",
                "google_ads_converted_at",
                "google_ads_conversion_error",
            ]
        )
        logger.info(
            f"Successfully sent conversion for lead {lead.id} (GCLID: {lead.gclid}) "
            f"to Google Ads (Conversion Action: {conversion_action_id})"
        )
        return True
    else:
        # Save error
        lead.google_ads_conversion_error = error_msg or "Unknown error"
        lead.save(update_fields=["google_ads_conversion_error"])
        logger.error(
            f"Failed to send conversion for lead {lead.id} (GCLID: {lead.gclid}) "
            f"to Google Ads: {error_msg}"
        )
        return False


def send_converted_leads_to_google_ads(
    batch_size: Optional[int] = None,
    force_resend: bool = False,
) -> dict:
    """
    Send offline conversions for all converted leads with GCLID to Google Ads.

    Args:
        batch_size: Maximum number of leads to process (None for all)
        force_resend: If True, resend even if already synced

    Returns:
        Dictionary with results:
        {
            "total": int,
            "processed": int,
            "successful": int,
            "failed": int,
            "skipped": int,
            "errors": list
        }
    """
    logger.info("Starting Google Ads conversion upload for converted leads")

    # Query for converted leads with GCLID
    query = Q(status="converted") & Q(gclid__isnull=False) & ~Q(gclid="")

    if not force_resend:
        query &= Q(synced_to_google_ads=False)

    converted_leads = Lead.objects.filter(query).exclude(is_deleted=True)

    if batch_size:
        converted_leads = converted_leads[:batch_size]

    total_count = converted_leads.count()

    if total_count == 0:
        logger.info("No converted leads with GCLID found for conversion upload")
        return {
            "total": 0,
            "processed": 0,
            "successful": 0,
            "failed": 0,
            "skipped": 0,
            "errors": [],
        }

    logger.info(f"Found {total_count} converted lead(s) to process")

    results = {
        "total": total_count,
        "processed": 0,
        "successful": 0,
        "failed": 0,
        "skipped": 0,
        "errors": [],
    }

    for lead in converted_leads:
        try:
            # Skip if already synced and not forcing resend
            if lead.synced_to_google_ads and not force_resend:
                results["skipped"] += 1
                continue

            # Send conversion
            success = send_conversion_to_google_ads(
                lead=lead,
                conversion_value=None,  # Can be customized based on lead data
                currency_code="USD",
                order_id=f"lead-{lead.id}",
            )

            results["processed"] += 1

            if success:
                results["successful"] += 1
            else:
                results["failed"] += 1
                results["errors"].append(
                    {
                        "lead_id": lead.id,
                        "gclid": lead.gclid,
                        "email": lead.email,
                        "error": lead.google_ads_conversion_error or "Unknown error",
                    }
                )

        except Exception as e:
            error_msg = f"Exception processing lead {lead.id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            results["failed"] += 1
            results["errors"].append(
                {
                    "lead_id": lead.id,
                    "gclid": lead.gclid if lead.gclid else "N/A",
                    "email": lead.email if lead.email else "N/A",
                    "error": error_msg,
                }
            )

    logger.info(
        f"Google Ads conversion upload completed. "
        f"Total: {results['total']}, "
        f"Successful: {results['successful']}, "
        f"Failed: {results['failed']}, "
        f"Skipped: {results['skipped']}"
    )

    return results

