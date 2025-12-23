"""
Celery tasks for consent management.
"""
import logging
from datetime import timedelta
from celery import shared_task
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db.models import Q
from .models import Consent
from leads.services import get_email_service

logger = logging.getLogger(__name__)
User = get_user_model()


@shared_task(name="consent.expire_old_consents_and_send_renewal")
def expire_old_consents_and_send_renewal_task(
    expiration_months: int = None,
    dry_run: bool = False
):
    """
    Periodic task to expire consents older than specified months and send renewal emails.
    
    This task:
    1. Finds consents granted more than X months ago that are still active
    2. Marks them as expired
    3. Sends renewal request emails to users
    
    Args:
        expiration_months: Number of months after which to expire consents (default: 12)
        dry_run: If True, only logs what would be done without making changes
        
    Returns:
        dict: Summary of actions taken
    """
    from django.conf import settings
    
    # Get expiration period from settings or use default
    if expiration_months is None:
        expiration_months = getattr(
            settings, "CONSENT_EXPIRATION_MONTHS", 12
        )
    
    logger.info(
        f"Starting consent expiration task (expiration_months={expiration_months}, dry_run={dry_run})"
    )
    
    # Calculate cutoff date (X months ago)
    cutoff_date = timezone.now() - timedelta(days=expiration_months * 30)
    
    # Find consents that need to be expired
    # Criteria:
    # 1. Status is "granted" (active)
    # 2. Timestamp is older than cutoff_date OR expires_at is older than cutoff_date
    # 3. Not already expired
    expired_consents_query = Consent.objects.filter(
        status="granted"
    ).filter(
        Q(timestamp__lt=cutoff_date) | Q(expires_at__lt=cutoff_date)
    ).exclude(
        status="expired"
    ).select_related("user")
    
    expired_consents = list(expired_consents_query)
    total_count = len(expired_consents)
    
    logger.info(f"Found {total_count} consent(s) to expire")
    
    if total_count == 0:
        return {
            "status": "completed",
            "message": "No consents to expire",
            "expired_count": 0,
            "emails_sent": 0,
            "emails_failed": 0,
        }
    
    # Group consents by user to avoid duplicate emails
    user_consents = {}
    for consent in expired_consents:
        user_id = consent.user.id
        if user_id not in user_consents:
            user_consents[user_id] = {
                "user": consent.user,
                "consents": []
            }
        user_consents[user_id]["consents"].append(consent)
    
    expired_count = 0
    emails_sent = 0
    emails_failed = 0
    
    # Process each user's consents
    for user_id, user_data in user_consents.items():
        user = user_data["user"]
        consents = user_data["consents"]
        
        # Skip if user has no email
        if not user.email:
            logger.warning(f"User {user_id} has no email. Skipping renewal email.")
            # Still expire consents
            if not dry_run:
                for consent in consents:
                    consent.status = "expired"
                    if not consent.expires_at:
                        consent.expires_at = timezone.now()
                    consent.save()
                    expired_count += 1
            continue
        
        # Expire consents
        consent_types_expired = []
        for consent in consents:
            consent_types_expired.append({
                "type": consent.consent_type,
                "display": consent.get_consent_type_display(),
                "granted_at": consent.timestamp,
            })
            
            if not dry_run:
                consent.status = "expired"
                if not consent.expires_at:
                    consent.expires_at = timezone.now()
                consent.save()
                expired_count += 1
        
        # Send renewal email
        if not dry_run:
            try:
                email_service = get_email_service()
                success = send_consent_renewal_email(
                    email_service=email_service,
                    user=user,
                    expired_consents=consent_types_expired,
                )
            except Exception as e:
                logger.error(f"Error getting email service: {str(e)}", exc_info=True)
                success = False
            
            if success:
                emails_sent += 1
                logger.info(
                    f"Renewal email sent successfully to {user.email} "
                    f"for {len(consents)} expired consent(s)"
                )
            else:
                emails_failed += 1
                logger.error(
                    f"Failed to send renewal email to {user.email}"
                )
        else:
            # Dry run - just log
            logger.info(
                f"[DRY RUN] Would send renewal email to {user.email} "
                f"for {len(consents)} consent(s): {[c['type'] for c in consent_types_expired]}"
            )
            expired_count += len(consents)
    
    if dry_run:
        logger.info(f"[DRY RUN] Would expire {expired_count} consent(s) and send {len(user_consents)} email(s)")
    
    result = {
        "status": "completed",
        "message": f"Expired {expired_count} consent(s), sent {emails_sent} email(s)",
        "expired_count": expired_count,
        "emails_sent": emails_sent,
        "emails_failed": emails_failed,
        "dry_run": dry_run,
    }
    
    logger.info(f"Consent expiration task completed: {result}")
    return result


def send_consent_renewal_email(
    email_service,
    user,
    expired_consents,
):
    """
    Send consent renewal email to user.
    
    Args:
        email_service: Email service instance
        user: User instance
        expired_consents: List of expired consent info dictionaries
        
    Returns:
        bool: True if email sent successfully
    """
    from django.conf import settings
    
    # Get base URL for renewal links
    base_url = getattr(settings, "FRONTEND_URL", "http://localhost:3000")
    
    # Build consent list HTML
    consent_list_html = ""
    consent_list_text = ""
    
    for consent_info in expired_consents:
        consent_type_display = consent_info["display"]
        granted_date = consent_info["granted_at"].strftime("%B %d, %Y")
        
        renewal_url = f"{base_url}/consent/renewal?type={consent_info['type']}"
        
        consent_list_html += f"""
            <li style="margin-bottom: 15px; padding: 15px; background-color: #f8f9fa; border-left: 4px solid #ffc107; border-radius: 4px;">
                <strong>{consent_type_display}</strong><br>
                <span style="color: #666; font-size: 14px;">Originally granted on {granted_date}</span><br>
                <a href="{renewal_url}" 
                   style="display: inline-block; margin-top: 10px; padding: 10px 20px; background-color: #007bff; color: white; text-decoration: none; border-radius: 4px; font-weight: bold;">
                    Renew Consent
                </a>
            </li>
        """
        
        consent_list_text += f"""
- {consent_type_display} (granted on {granted_date})
  Renew at: {renewal_url}
"""
    
    # Email subject
    if len(expired_consents) == 1:
        subject = "Your Consent Has Expired - Renewal Required"
    else:
        subject = f"Your {len(expired_consents)} Consents Have Expired - Renewal Required"
    
    # HTML content
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Consent Renewal Required</title>
    </head>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
        <div style="background-color: #fff3cd; padding: 20px; border-radius: 5px; margin-bottom: 20px; border-left: 4px solid #ffc107;">
            <h1 style="color: #856404; margin-top: 0;">⚠️ Consent Renewal Required</h1>
        </div>
        
        <p>Dear {user.get_full_name() or user.email},</p>
        
        <p>We're reaching out to let you know that the following consent(s) have expired and need to be renewed:</p>
        
        <ul style="list-style: none; padding: 0; margin: 20px 0;">
            {consent_list_html}
        </ul>
        
        <p>To continue receiving our services, please renew your consent(s) by clicking the "Renew Consent" button(s) above or visiting:</p>
        
        <p style="text-align: center; margin: 30px 0;">
            <a href="{base_url}/consent/renewal" 
               style="display: inline-block; padding: 15px 30px; background-color: #28a745; color: white; text-decoration: none; border-radius: 5px; font-weight: bold; font-size: 16px;">
                Manage All Consents
            </a>
        </p>
        
        <div style="background-color: #e7f3ff; padding: 15px; border-radius: 5px; margin: 20px 0;">
            <p style="margin: 0; font-size: 14px;">
                <strong>Why is renewal required?</strong><br>
                To comply with data protection regulations and ensure you maintain control over your personal data, 
                we require periodic renewal of your consent preferences. This helps us keep your information up to date 
                and respect your privacy choices.
            </p>
        </div>
        
        <p>If you have any questions or concerns, please don't hesitate to contact our support team.</p>
        
        <p>Best regards,<br>
        <strong>{email_service.from_name}</strong></p>
        
        <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
        <p style="font-size: 12px; color: #999; text-align: center;">
            This is an automated email. If you believe you received this in error, please contact support.
        </p>
    </body>
    </html>
    """
    
    # Plain text content
    plain_text_content = f"""
Consent Renewal Required

Dear {user.get_full_name() or user.email},

We're reaching out to let you know that the following consent(s) have expired and need to be renewed:

{consent_list_text}

To continue receiving our services, please renew your consent(s) by visiting:
{base_url}/consent/renewal

Why is renewal required?
To comply with data protection regulations and ensure you maintain control over your personal data, 
we require periodic renewal of your consent preferences. This helps us keep your information up to date 
and respect your privacy choices.

If you have any questions or concerns, please don't hesitate to contact our support team.

Best regards,
{email_service.from_name}

---
This is an automated email. If you believe you received this in error, please contact support.
    """
    
    # Send email
    return email_service.send_email(
        to_email=user.email,
        subject=subject,
        html_content=html_content,
        plain_text_content=plain_text_content,
        to_name=user.get_full_name() or None,
        categories=["consent_renewal", "automated", "compliance"],
        custom_args={
            "user_id": str(user.id),
            "expired_count": str(len(expired_consents)),
        },
    )


@shared_task(name="accounting.consent.send_consent_renewal_reminder")
def send_consent_renewal_reminder_task(
    user_id: int,
    consent_type: str = None
):
    """
    Send a reminder email to a specific user about consent renewal.
    
    Args:
        user_id: User ID to send reminder to
        consent_type: Specific consent type (optional)
        
    Returns:
        dict: Task result
    """
    try:
        user = User.objects.get(id=user_id)
        
        # Find expired consents for this user
        query = Consent.objects.filter(
            user=user,
            status="expired"
        ).order_by("-timestamp")
        
        if consent_type:
            query = query.filter(consent_type=consent_type)
        
        expired_consents = list(query[:10])  # Limit to recent 10
        
        if not expired_consents:
            return {
                "status": "skipped",
                "message": f"No expired consents found for user {user_id}",
            }
        
        # Prepare consent info
        consent_types_expired = [
            {
                "type": c.consent_type,
                "display": c.get_consent_type_display(),
                "granted_at": c.timestamp,
            }
            for c in expired_consents
        ]
        
        # Send email
        email_service = get_email_service()
        success = send_consent_renewal_email(
            email_service=email_service,
            user=user,
            expired_consents=consent_types_expired,
        )
        
        if success:
            return {
                "status": "success",
                "message": f"Renewal reminder sent to {user.email}",
                "user_id": user_id,
            }
        else:
            return {
                "status": "failed",
                "message": f"Failed to send renewal reminder to {user.email}",
                "user_id": user_id,
            }
    
    except User.DoesNotExist:
        return {
            "status": "error",
            "message": f"User {user_id} not found",
        }
    except Exception as e:
        logger.error(f"Error sending consent renewal reminder: {str(e)}", exc_info=True)
        return {
            "status": "error",
            "message": str(e),
        }

