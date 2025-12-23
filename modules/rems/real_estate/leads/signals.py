"""
Django signals for leads app.

This module contains signal handlers for lead-related events,
such as sending welcome emails when a new lead is created.
"""
import logging
import os
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.conf import settings
from real_estate.leads.models import Lead
# Defer task import to avoid circular import during app initialization
# from real_estate.leads.tasks import send_welcome_email_task
from real_estate.leads.services.google_ads_conversion import send_conversion_to_google_ads
from real_estate.leads.services.segment_lead_tracker import send_lead_to_segment, identify_lead_in_segment
from shared.monitoring.middleware import record_lead_created, record_conversion

logger = logging.getLogger(__name__)

# Store old status before save to detect changes
_old_lead_status = {}


@receiver(post_save, sender=Lead)
def send_welcome_email_on_lead_creation(sender, instance, created, **kwargs):
    """
    Signal handler to send welcome email when a new lead is created.

    This signal:
    - Triggers only when a new lead is created (not updated)
    - Checks if email is available
    - Sends the welcome email asynchronously via Celery
    - Handles errors gracefully

    Args:
        sender: The Lead model class
        instance: The Lead instance that was saved
        created: Boolean indicating if this is a new record
        **kwargs: Additional keyword arguments
    """
    # Only process new leads (not updates)
    if not created:
        return

    # Skip if lead is deleted
    if instance.is_deleted:
        logger.debug(f"Skipping welcome email for deleted lead ID: {instance.id}")
        return

    # Skip if email is not provided
    if not instance.email:
        logger.warning(
            f"Cannot send welcome email: Lead ID {instance.id} does not have an email address"
        )
        return

    # Check if SendGrid is configured
    sendgrid_api_key = getattr(settings, "SENDGRID_API_KEY", None)
    if not sendgrid_api_key:
        logger.warning(
            "SENDGRID_API_KEY not configured. Skipping welcome email for lead ID: "
            f"{instance.id}"
        )
        return

    try:
        # Import here to avoid circular import during app initialization
        from real_estate.leads.tasks import send_welcome_email_task
        # Send welcome email asynchronously
        logger.info(f"Triggering welcome email task for lead ID: {instance.id}")
        send_welcome_email_task.delay(instance.id)
        logger.info(f"Welcome email task queued successfully for lead ID: {instance.id}")
        
        # Record Prometheus metric
        record_lead_created(lead_source=instance.lead_source or "unknown")
        
        # Invalidate lead list cache when a new lead is created
        try:
            from marketing_site.cache_utils import invalidate_lead_list_cache
            invalidate_lead_list_cache()
        except Exception as cache_error:
            logger.debug(f"Failed to invalidate lead list cache: {str(cache_error)}")

    except Exception as e:
        # Log error but don't raise exception to prevent blocking lead creation
        logger.error(
            f"Failed to queue welcome email task for lead ID {instance.id}: {str(e)}",
            exc_info=True,
        )


@receiver(pre_save, sender=Lead)
def track_lead_status_change(sender, instance, **kwargs):
    """Track old status before save to detect changes."""
    if instance.pk:
        try:
            old_instance = Lead.objects.get(pk=instance.pk)
            _old_lead_status[instance.pk] = old_instance.status
        except Lead.DoesNotExist:
            _old_lead_status[instance.pk] = None


@receiver(post_save, sender=Lead)
def send_conversion_to_google_ads_on_conversion(sender, instance, created, **kwargs):
    """
    Signal handler to send conversion to Google Ads when lead status changes to 'converted'.

    This signal:
    - Triggers when lead status changes to 'converted'
    - Requires GCLID to be present
    - Sends conversion synchronously (can be made async if needed)
    - Handles errors gracefully

    Args:
        sender: The Lead model class
        instance: The Lead instance that was saved
        created: Boolean indicating if this is a new record
        **kwargs: Additional keyword arguments
    """
    # Only process if status is 'converted' and has GCLID
    if instance.status != "converted" or not instance.gclid:
        # Clean up tracking
        if instance.pk in _old_lead_status:
            del _old_lead_status[instance.pk]
        return

    # Skip if already synced
    if instance.synced_to_google_ads:
        # Clean up tracking
        if instance.pk in _old_lead_status:
            del _old_lead_status[instance.pk]
        return

    # Check if status changed to 'converted'
    status_changed = False
    if created:
        # New lead created with 'converted' status
        status_changed = True
    elif instance.pk in _old_lead_status:
        old_status = _old_lead_status[instance.pk]
        # Status changed from something else to 'converted'
        status_changed = (old_status != "converted")
        # Clean up tracking
        del _old_lead_status[instance.pk]
    else:
        # Can't determine if status changed, but status is 'converted' and not synced
        # Send anyway to be safe
        status_changed = True

    if status_changed:
        try:
            logger.info(
                f"Lead {instance.id} status changed to 'converted'. "
                f"Sending conversion to Google Ads (GCLID: {instance.gclid})."
            )
            send_conversion_to_google_ads(lead=instance)
            
            # Record Prometheus metric
            record_conversion(conversion_type="lead_conversion")
        except Exception as e:
            logger.error(
                f"Failed to send conversion to Google Ads for lead ID {instance.id}: {str(e)}",
                exc_info=True,
            )


@receiver(post_save, sender=Lead)
def send_lead_to_segment_on_creation(sender, instance, created, **kwargs):
    """
    Signal handler to send lead data to Segment when a new lead is created.

    This signal:
    - Triggers only when a new lead is created (not updated)
    - Sends lead data as a track event to Segment
    - Also sends an identify event to build user profile
    - Handles errors gracefully without blocking lead creation

    Args:
        sender: The Lead model class
        instance: The Lead instance that was saved
        created: Boolean indicating if this is a new record
        **kwargs: Additional keyword arguments
    """
    # Only process new leads (not updates)
    if not created:
        return

    # Skip if lead is deleted
    if instance.is_deleted:
        logger.debug(f"Skipping Segment event for deleted lead ID: {instance.id}")
        return

    # Check if Segment is configured
    segment_write_key = getattr(settings, "SEGMENT_WRITE_KEY", None) or os.getenv("SEGMENT_WRITE_KEY")
    if not segment_write_key:
        logger.debug("SEGMENT_WRITE_KEY not configured. Skipping Segment event.")
        return

    try:
        # Send track event (Lead Created)
        logger.info(f"Sending lead {instance.id} to Segment as 'Lead Created' event")
        send_lead_to_segment(lead=instance, event_name="Lead Created")

        # Send identify event to build user profile
        if instance.email:
            logger.info(f"Identifying lead {instance.id} in Segment")
            identify_lead_in_segment(lead=instance)

    except Exception as e:
        # Log error but don't raise exception to prevent blocking lead creation
        logger.error(
            f"Failed to send lead {instance.id} to Segment: {str(e)}",
            exc_info=True,
        )

