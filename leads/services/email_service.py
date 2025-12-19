"""
Email service module for sending emails via SendGrid.

This module provides functionality to send emails using the SendGrid API
with proper error handling and logging.
"""
import logging
import os
from typing import Optional, Dict, List
from django.conf import settings
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, Content, Personalization
from django.core.exceptions import ImproperlyConfigured

logger = logging.getLogger(__name__)


class SendGridEmailService:
    """
    Service class for sending emails via SendGrid API.
    """

    def __init__(self):
        """Initialize the SendGrid email service."""
        self.api_key = getattr(settings, "SENDGRID_API_KEY", None)
        self.from_email = getattr(settings, "SENDGRID_FROM_EMAIL", "noreply@example.com")
        self.from_name = getattr(settings, "SENDGRID_FROM_NAME", "Marketing Site")

        if not self.api_key:
            logger.warning("SENDGRID_API_KEY is not configured. Email sending will fail.")
            # Don't raise error here to allow graceful degradation

        try:
            self.client = SendGridAPIClient(self.api_key) if self.api_key else None
        except Exception as e:
            logger.error(f"Failed to initialize SendGrid client: {str(e)}")
            self.client = None

    def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        plain_text_content: Optional[str] = None,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
        to_name: Optional[str] = None,
        reply_to: Optional[str] = None,
        categories: Optional[List[str]] = None,
        custom_args: Optional[Dict[str, str]] = None,
    ) -> bool:
        """
        Send an email using SendGrid API.

        Args:
            to_email: Recipient email address
            subject: Email subject
            html_content: HTML content of the email
            plain_text_content: Plain text content (optional, auto-generated from HTML if not provided)
            from_email: Sender email (defaults to SENDGRID_FROM_EMAIL)
            from_name: Sender name (defaults to SENDGRID_FROM_NAME)
            to_name: Recipient name (optional)
            reply_to: Reply-to email address (optional)
            categories: List of categories for email tracking (optional)
            custom_args: Custom arguments to attach to email (optional)

        Returns:
            True if email was sent successfully, False otherwise
        """
        if not self.client:
            logger.error("SendGrid client not initialized. Cannot send email.")
            return False

        if not self.api_key:
            logger.error("SENDGRID_API_KEY is not configured. Cannot send email.")
            return False

        try:
            # Use provided from_email/from_name or fall back to defaults
            sender_email = from_email or self.from_email
            sender_name = from_name or self.from_name

            # Create email message
            message = Mail(
                from_email=Email(sender_email, sender_name),
                to_emails=Email(to_email, to_name) if to_name else to_email,
                subject=subject,
                html_content=html_content,
            )

            # Add plain text content if provided
            if plain_text_content:
                message.add_content(Content("text/plain", plain_text_content))

            # Add reply-to if provided
            if reply_to:
                message.reply_to = Email(reply_to)

            # Add categories if provided
            if categories:
                for category in categories:
                    message.add_category(category)

            # Add custom arguments if provided
            if custom_args:
                personalization = Personalization()
                for key, value in custom_args.items():
                    personalization.add_custom_arg(key, value)
                message.add_personalization(personalization)

            # Send email
            response = self.client.send(message)

            # Log success
            logger.info(
                f"Email sent successfully to {to_email}. "
                f"Subject: {subject}. Status code: {response.status_code}"
            )

            return True

        except Exception as e:
            logger.error(
                f"Failed to send email to {to_email}. Subject: {subject}. Error: {str(e)}",
                exc_info=True,
            )
            return False

    def send_welcome_email(
        self,
        to_email: str,
        to_name: str,
        lead_id: Optional[int] = None,
        company_name: Optional[str] = None,
    ) -> bool:
        """
        Send a welcome email to a new lead.

        Args:
            to_email: Recipient email address
            to_name: Recipient name
            lead_id: Lead ID for tracking (optional)
            company_name: Company name (optional)

        Returns:
            True if email was sent successfully, False otherwise
        """
        subject = "Welcome to Our Marketing Platform!"

        # HTML content for welcome email
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Welcome</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="background-color: #f8f9fa; padding: 20px; border-radius: 5px; margin-bottom: 20px;">
                <h1 style="color: #007bff; margin-top: 0;">Welcome, {to_name}!</h1>
            </div>
            
            <p>Thank you for joining our platform. We're excited to have you on board!</p>
            
            <p>We're committed to providing you with the best marketing solutions and support.</p>
            
            {f'<p>As a valued member of <strong>{company_name}</strong>, you can expect:</p>' if company_name else ''}
            
            <ul style="list-style-type: none; padding: 0;">
                <li style="padding: 10px; background-color: #f8f9fa; margin-bottom: 10px; border-left: 4px solid #007bff;">
                    ✓ Access to our latest marketing tools and resources
                </li>
                <li style="padding: 10px; background-color: #f8f9fa; margin-bottom: 10px; border-left: 4px solid #007bff;">
                    ✓ Personalized recommendations based on your needs
                </li>
                <li style="padding: 10px; background-color: #f8f9fa; margin-bottom: 10px; border-left: 4px solid #007bff;">
                    ✓ Dedicated support from our team
                </li>
            </ul>
            
            <p>If you have any questions or need assistance, please don't hesitate to reach out to us.</p>
            
            <p>Best regards,<br>
            <strong>{self.from_name}</strong></p>
            
            <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
            <p style="font-size: 12px; color: #999; text-align: center;">
                This is an automated email. Please do not reply to this message.
            </p>
        </body>
        </html>
        """

        # Plain text version
        plain_text_content = f"""
Welcome, {to_name}!

Thank you for joining our platform. We're excited to have you on board!

We're committed to providing you with the best marketing solutions and support.
{f'As a valued member of {company_name}, ' if company_name else ''}you can expect:

- Access to our latest marketing tools and resources
- Personalized recommendations based on your needs
- Dedicated support from our team

If you have any questions or need assistance, please don't hesitate to reach out to us.

Best regards,
{self.from_name}

---
This is an automated email. Please do not reply to this message.
        """

        # Prepare custom args for tracking
        custom_args = {}
        if lead_id:
            custom_args["lead_id"] = str(lead_id)

        # Send email
        return self.send_email(
            to_email=to_email,
            subject=subject,
            html_content=html_content,
            plain_text_content=plain_text_content,
            to_name=to_name,
            categories=["welcome_email", "automated"],
            custom_args=custom_args,
        )


# Singleton instance
_email_service = None


def get_email_service() -> SendGridEmailService:
    """
    Get the singleton email service instance.

    Returns:
        SendGridEmailService instance
    """
    global _email_service
    if _email_service is None:
        _email_service = SendGridEmailService()
    return _email_service

