"""
Celery tasks for leads app.

This module contains Celery tasks for asynchronous operations related to leads,
such as sending welcome emails and syncing to HubSpot CRM.
"""
import logging
import importlib.util
import sys

# Fix circular import: import celery package directly, avoiding local celery.py
# Remove local celery from modules if it was incorrectly imported
if 'celery' in sys.modules:
    mod = sys.modules['celery']
    # Check if it's the local file (has 'app' attribute from our celery.py)
    if hasattr(mod, '__file__') and 'rems' in str(mod.__file__):
        del sys.modules['celery']

# Now import from the actual celery package
from celery import shared_task
from django.db.models import Q
from django.utils import timezone
from real_estate.leads.models import Lead
from real_estate.leads.services.email_service import get_email_service
from real_estate.leads.services.hubspot_service import get_hubspot_service
from real_estate.leads.services.google_ads_conversion import send_converted_leads_to_google_ads

logger = logging.getLogger(__name__)


@shared_task(bind=True, name="leads.send_welcome_email", max_retries=3)
def send_welcome_email_task(self, lead_id: int):
    """
    Celery task to send a welcome email to a new lead.

    This task:
    - Retrieves the lead from the database
    - Sends a welcome email using SendGrid
    - Handles errors and retries
    - Logs all operations

    Args:
        lead_id: The ID of the lead to send the email to

    Returns:
        dict: Task result with status and message
    """
    try:
        logger.info(f"Starting welcome email task for lead ID: {lead_id}")

        # Retrieve the lead
        try:
            lead = Lead.objects.get(id=lead_id, is_deleted=False)
        except Lead.DoesNotExist:
            error_msg = f"Lead with ID {lead_id} not found or has been deleted"
            logger.error(error_msg)
            return {
                "status": "error",
                "message": error_msg,
                "lead_id": lead_id,
            }

        # Check if email is provided
        if not lead.email:
            error_msg = f"Lead ID {lead_id} does not have an email address"
            logger.error(error_msg)
            return {
                "status": "error",
                "message": error_msg,
                "lead_id": lead_id,
            }

        # Get email service
        email_service = get_email_service()

        # Get company name if available
        company_name = None
        if lead.company:
            company_name = lead.company.name

        # Send welcome email
        success = email_service.send_welcome_email(
            to_email=lead.email,
            to_name=lead.name,
            lead_id=lead.id,
            company_name=company_name,
        )

        if success:
            logger.info(
                f"Welcome email sent successfully to {lead.email} for lead ID {lead_id}"
            )
            return {
                "status": "success",
                "message": f"Welcome email sent successfully to {lead.email}",
                "lead_id": lead_id,
                "email": lead.email,
            }
        else:
            error_msg = f"Failed to send welcome email to {lead.email} for lead ID {lead_id}"
            logger.error(error_msg)
            # Retry the task
            raise Exception(error_msg)

    except Exception as exc:
        logger.error(
            f"Error sending welcome email to lead ID {lead_id}: {str(exc)}",
            exc_info=True,
        )

        # Retry logic
        try:
            raise self.retry(exc=exc, countdown=60 * (self.request.retries + 1))
        except Exception as retry_exc:
            logger.error(
                f"Max retries exceeded for lead ID {lead_id}. "
                f"Final error: {str(retry_exc)}"
            )
            return {
                "status": "error",
                "message": f"Failed to send email after retries: {str(exc)}",
                "lead_id": lead_id,
            }


@shared_task(name="real_estate.leads.send_welcome_email_batch")
def send_welcome_email_batch_task(lead_ids: list):
    """
    Celery task to send welcome emails to multiple leads in batch.

    Args:
        lead_ids: List of lead IDs to send emails to

    Returns:
        dict: Summary of task execution
    """
    logger.info(f"Starting batch welcome email task for {len(lead_ids)} leads")

    results = {
        "total": len(lead_ids),
        "successful": 0,
        "failed": 0,
        "errors": [],
    }

    for lead_id in lead_ids:
        try:
            result = send_welcome_email_task.delay(lead_id)
            if result.status == "SUCCESS":
                task_result = result.get()
                if task_result.get("status") == "success":
                    results["successful"] += 1
                else:
                    results["failed"] += 1
                    results["errors"].append(
                        {"lead_id": lead_id, "error": task_result.get("message")}
                    )
            else:
                results["failed"] += 1
                results["errors"].append(
                    {"lead_id": lead_id, "error": "Task failed"}
                )
        except Exception as e:
            logger.error(f"Error processing lead ID {lead_id} in batch: {str(e)}")
            results["failed"] += 1
            results["errors"].append({"lead_id": lead_id, "error": str(e)})

    logger.info(
        f"Batch welcome email task completed. "
        f"Successful: {results['successful']}, Failed: {results['failed']}"
    )

    return results


@shared_task(name="leads.sync_leads_to_hubspot")
def sync_leads_to_hubspot_task(batch_size: int = 50):
    """
    Celery periodic task to sync unsent leads to HubSpot CRM.
    
    This task:
    - Finds all leads that haven't been synced to HubSpot
    - Syncs them to HubSpot via REST API
    - Marks successfully synced leads with synced_to_hubspot=True
    - Logs errors for failed syncs
    - Runs hourly via Celery Beat
    
    Args:
        batch_size: Maximum number of leads to process in one run
        
    Returns:
        dict: Summary of sync operation
    """
    logger.info("Starting HubSpot sync task for unsent leads")
    
    # Get HubSpot service
    hubspot_service = get_hubspot_service()
    
    # Check if HubSpot API key is configured
    if not hubspot_service.api_key:
        logger.warning("HUBSPOT_API_KEY not configured. Skipping HubSpot sync.")
        return {
            "status": "skipped",
            "message": "HUBSPOT_API_KEY not configured",
            "total": 0,
            "successful": 0,
            "failed": 0,
        }
    
    # Find unsynced leads (not deleted, not already synced, has email)
    unsynced_leads = Lead.objects.filter(
        is_deleted=False,
        synced_to_hubspot=False,
        email__isnull=False,
    ).exclude(email="")[:batch_size]
    
    total_count = unsynced_leads.count()
    
    if total_count == 0:
        logger.info("No unsynced leads found. Sync task completed.")
        return {
            "status": "success",
            "message": "No unsynced leads found",
            "total": 0,
            "successful": 0,
            "failed": 0,
        }
    
    logger.info(f"Found {total_count} unsynced lead(s) to sync")
    
    results = {
        "total": total_count,
        "successful": 0,
        "failed": 0,
        "errors": [],
    }
    
    for lead in unsynced_leads:
        try:
            logger.info(f"Syncing lead ID {lead.id} ({lead.email}) to HubSpot")
            
            # Sync lead to HubSpot
            success, contact_id = hubspot_service.sync_lead_to_hubspot(lead)
            
            if success:
                # Mark as synced
                lead.synced_to_hubspot = True
                lead.hubspot_synced_at = timezone.now()
                lead.hubspot_sync_error = ""  # Clear any previous errors
                
                # Update contact ID if it's a new contact
                if contact_id and not lead.hubspot_contact_id:
                    lead.hubspot_contact_id = contact_id
                
                lead.save(update_fields=[
                    "synced_to_hubspot",
                    "hubspot_synced_at",
                    "hubspot_sync_error",
                    "hubspot_contact_id",
                    "updated_at",
                ])
                
                results["successful"] += 1
                logger.info(
                    f"Successfully synced lead ID {lead.id} to HubSpot "
                    f"(Contact ID: {contact_id or lead.hubspot_contact_id})"
                )
            else:
                # Mark sync as failed but don't update synced_to_hubspot
                error_msg = f"Failed to sync lead ID {lead.id} to HubSpot"
                lead.hubspot_sync_error = error_msg
                lead.save(update_fields=["hubspot_sync_error", "updated_at"])
                
                results["failed"] += 1
                results["errors"].append({
                    "lead_id": lead.id,
                    "email": lead.email,
                    "error": error_msg,
                })
                logger.error(f"Failed to sync lead ID {lead.id} to HubSpot")
        
        except Exception as e:
            error_msg = f"Exception while syncing lead ID {lead.id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            
            # Update lead with error message
            try:
                lead.hubspot_sync_error = error_msg
                lead.save(update_fields=["hubspot_sync_error", "updated_at"])
            except Exception as save_error:
                logger.error(f"Failed to save error for lead ID {lead.id}: {str(save_error)}")
            
            results["failed"] += 1
            results["errors"].append({
                "lead_id": lead.id,
                "email": lead.email if lead.email else "N/A",
                "error": error_msg,
            })
    
    logger.info(
        f"HubSpot sync task completed. "
        f"Total: {results['total']}, "
        f"Successful: {results['successful']}, "
        f"Failed: {results['failed']}"
    )
    
    return {
        "status": "completed",
        "message": f"Synced {results['successful']} of {results['total']} leads",
        **results,
    }


@shared_task(name="real_estate.leads.send_google_ads_conversions")
def send_google_ads_conversions_task(batch_size: int = 50, force_resend: bool = False):
    """
    Celery periodic task to send offline conversions to Google Ads.
    
    This task:
    - Finds all converted leads with GCLID that haven't been sent
    - Sends conversions to Google Ads API
    - Marks successfully sent conversions
    - Logs errors for failed conversions
    - Runs hourly via Celery Beat
    
    Args:
        batch_size: Maximum number of leads to process in one run (default: 50)
        force_resend: If True, resend even if already synced (default: False)
        
    Returns:
        dict: Summary of conversion upload operation
    """
    logger.info("Starting Google Ads conversion upload task")

    try:
        results = send_converted_leads_to_google_ads(
            batch_size=batch_size,
            force_resend=force_resend,
        )

        return {
            "status": "completed",
            "message": f"Sent {results['successful']} of {results['total']} conversions to Google Ads",
            **results,
        }

    except Exception as e:
        error_msg = f"Error in Google Ads conversion upload task: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return {
            "status": "failed",
            "message": error_msg,
            "total": 0,
            "processed": 0,
            "successful": 0,
            "failed": 0,
            "skipped": 0,
            "errors": [{"error": error_msg}],
        }

