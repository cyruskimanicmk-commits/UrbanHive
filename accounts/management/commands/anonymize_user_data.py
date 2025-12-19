"""
Django management command to anonymize user data for GDPR compliance.

This command:
- Anonymizes PII in user accounts
- Anonymizes related data in leads, events, consents
- Uses consistent hashing to preserve relationships
- Creates audit log of anonymization

Usage:
    python manage.py anonymize_user_data --email user@example.com
    python manage.py anonymize_user_data --user-id 123
    python manage.py anonymize_user_data --email user@example.com --force
    python manage.py anonymize_user_data --dry-run --email user@example.com
"""
import hashlib
import logging
import json
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.db.models import Q

User = get_user_model()

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Anonymize user data for GDPR compliance. Replaces PII with hashed placeholders."

    def add_arguments(self, parser):
        parser.add_argument(
            "--email",
            type=str,
            help="Email address of the user to anonymize",
        )
        parser.add_argument(
            "--user-id",
            type=int,
            help="ID of the user to anonymize",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Skip confirmation prompt",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be anonymized without making changes",
        )

    def handle(self, *args, **options):
        email = options.get("email")
        user_id = options.get("user_id")
        force = options.get("force", False)
        dry_run = options.get("dry_run", False)

        if not email and not user_id:
            raise CommandError("Either --email or --user-id must be provided.")

        # Find the user
        try:
            if user_id:
                user = User.objects.get(id=user_id)
            else:
                user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise CommandError(f"User not found: {email or user_id}")

        self.stdout.write(self.style.SUCCESS("=" * 80))
        self.stdout.write(self.style.SUCCESS("GDPR DATA ANONYMIZATION"))
        self.stdout.write(self.style.SUCCESS("=" * 80))
        self.stdout.write(f"\nUser: {user.email} (ID: {user.id})")
        self.stdout.write(f"Name: {user.get_full_name()}")

        if dry_run:
            self.stdout.write(self.style.WARNING("\n[DRY RUN MODE] No changes will be made."))

        # Show what will be anonymized
        self.show_anonymization_preview(user)

        # Confirm before proceeding
        if not force and not dry_run:
            confirm = input("\nAre you sure you want to anonymize this user's data? (yes/no): ")
            if confirm.lower() != "yes":
                self.stdout.write(self.style.WARNING("Anonymization cancelled."))
                return

        if dry_run:
            self.stdout.write(self.style.SUCCESS("\n[DRY RUN] Would anonymize data for user."))
            return

        # Store original email before anonymization
        original_email = user.email
        
        # Perform anonymization
        try:
            with transaction.atomic():
                # First anonymize related data (needs original email to find records)
                self.anonymize_related_data(user, original_email)
                # Then anonymize user (changes email, so must be last)
                self.anonymize_user(user, original_email)
                
            self.stdout.write(self.style.SUCCESS("\n[OK] User data anonymized successfully."))
            logger.info(f"User {user.id} ({user.email}) data anonymized for GDPR compliance")

        except Exception as e:
            logger.error(f"Error anonymizing user {user.id}: {str(e)}", exc_info=True)
            raise CommandError(f"Anonymization failed: {str(e)}")

    def show_anonymization_preview(self, user):
        """Show preview of what will be anonymized."""
        from leads.models import Lead
        from analytics.models import Event
        from consent.models import Consent

        # Count related records
        leads_count = Lead.objects.filter(email=user.email).count()
        events_count = Event.objects.filter(user=user).count()
        consents_count = Consent.objects.filter(user=user).count()

        self.stdout.write("\nData to be anonymized:")
        self.stdout.write(f"  - User account: {user.email}")
        self.stdout.write(f"  - Leads with matching email: {leads_count}")
        self.stdout.write(f"  - Events: {events_count}")
        self.stdout.write(f"  - Consent records: {consents_count}")

    def hash_value(self, value: str, prefix: str = "") -> str:
        """
        Create a consistent hash of a value.
        Uses SECRET_KEY as salt to ensure consistent hashing across runs.
        
        Args:
            value: The value to hash
            prefix: Optional prefix for the hashed value
            
        Returns:
            Hashed value with prefix
        """
        if not value:
            return ""
        
        # Use SECRET_KEY as salt for consistent hashing
        salt = settings.SECRET_KEY.encode("utf-8")
        value_bytes = str(value).encode("utf-8")
        
        # Create SHA256 hash
        hash_obj = hashlib.sha256(salt + value_bytes)
        hash_hex = hash_obj.hexdigest()[:16]  # Use first 16 chars for readability
        
        if prefix:
            return f"{prefix}_{hash_hex}"
        return hash_hex

    def anonymize_user(self, user, original_email: str = None):
        """Anonymize user account PII."""
        self.stdout.write("\nAnonymizing user account...")
        
        if original_email is None:
            original_email = user.email
        
        # Hash email (keep format for uniqueness)
        hashed_email = f"anon_{self.hash_value(original_email)}@anonymized.local"
        
        # Anonymize name fields
        hashed_first_name = f"Anon_{self.hash_value(original_email, 'f')[:8]}"
        hashed_last_name = f"User_{self.hash_value(original_email, 'l')[:8]}"
        
        # Update user
        user.email = hashed_email
        user.first_name = hashed_first_name
        user.last_name = hashed_last_name
        user.is_active = False  # Deactivate account
        user.save(update_fields=["email", "first_name", "last_name", "is_active"])
        
        self.stdout.write(f"  [OK] User email: {original_email} → {hashed_email}")
        self.stdout.write(f"  [OK] User name anonymized")
        
        return user

    def anonymize_related_data(self, user, original_email: str):
        """Anonymize related data in leads, events, and consents."""
        from leads.models import Lead, WebhookLog
        from analytics.models import Event
        from consent.models import Consent
        
        # Anonymize leads with matching email
        leads = Lead.objects.filter(email=original_email)
        if leads.exists():
            self.stdout.write(f"\nAnonymizing {leads.count()} lead(s)...")
            for lead in leads:
                self.anonymize_lead(lead, original_email)
            self.stdout.write(f"  [OK] {leads.count()} lead(s) anonymized")

        # Anonymize events
        events = Event.objects.filter(user=user)
        if events.exists():
            self.stdout.write(f"\nAnonymizing {events.count()} event(s)...")
            for event in events:
                self.anonymize_event(event)
            self.stdout.write(f"  [OK] {events.count()} event(s) anonymized")

        # Anonymize consents
        consents = Consent.objects.filter(user=user)
        if consents.exists():
            self.stdout.write(f"\nAnonymizing {consents.count()} consent record(s)...")
            for consent in consents:
                self.anonymize_consent(consent)
            self.stdout.write(f"  [OK] {consents.count()} consent record(s) anonymized")

        # Anonymize webhook logs that reference the user's email in payload
        webhook_logs = WebhookLog.objects.filter(
            Q(payload__icontains=original_email) | Q(error_message__icontains=original_email)
        )
        if webhook_logs.exists():
            self.stdout.write(f"\nAnonymizing {webhook_logs.count()} webhook log(s)...")
            for log in webhook_logs:
                self.anonymize_webhook_log(log, original_email)
            self.stdout.write(f"  [OK] {webhook_logs.count()} webhook log(s) anonymized")

    def anonymize_lead(self, lead, original_email: str):
        """Anonymize PII in Lead model."""
        # Hash email (consistent with user email hash if it's the same email)
        hashed_email = f"anon_{self.hash_value(original_email)}@anonymized.local"
        
        # Anonymize name
        hashed_name = f"Anon_{self.hash_value(original_email, 'lead')[:12]}"
        
        # Hash phone if exists
        hashed_phone = ""
        if lead.phone:
            hashed_phone = f"+{self.hash_value(lead.phone, 'phone')[:12]}"
        
        # Clear notes (may contain PII)
        lead.email = hashed_email
        lead.name = hashed_name
        lead.phone = hashed_phone
        lead.notes = "[Anonymized for GDPR compliance]"
        
        lead.save(update_fields=["email", "name", "phone", "notes"])

    def anonymize_event(self, event):
        """Anonymize PII in Event model."""
        # Note: We don't change the user FK to preserve relationships
        # But we anonymize other PII fields
        
        # Hash IP address
        if event.ip_address:
            event.ip_address = None  # Remove IP address
        
        # Anonymize URL/path if they contain PII
        if event.url:
            # Keep domain structure but remove specific identifiers
            event.url = self.anonymize_url(event.url)
        
        if event.path:
            # Remove user-specific paths
            if "/user/" in event.path or "/account/" in event.path or "/profile/" in event.path:
                event.path = "/anonymized"
        
        # Remove user agent (contains device fingerprinting)
        event.user_agent = ""
        
        # Anonymize event properties if they contain email/phone
        if event.event_properties:
            anonymized_props = self.anonymize_json_data(event.event_properties)
            event.event_properties = anonymized_props
        
        event.save(update_fields=["ip_address", "url", "path", "user_agent", "event_properties"])

    def anonymize_consent(self, consent):
        """Anonymize PII in Consent model."""
        # Remove IP address
        if consent.ip_address:
            consent.ip_address = None
        
        # Remove user agent
        consent.user_agent = ""
        
        # Anonymize metadata if it contains PII
        if consent.metadata:
            anonymized_metadata = self.anonymize_json_data(consent.metadata)
            consent.metadata = anonymized_metadata
        
        consent.save(update_fields=["ip_address", "user_agent", "metadata"])

    def anonymize_webhook_log(self, log, original_email: str):
        """Anonymize PII in WebhookLog model."""
        # Remove IP address
        if log.ip_address:
            log.ip_address = None
        
        # Remove user agent
        log.user_agent = ""
        
        # Anonymize payload if it contains email
        if log.payload and isinstance(log.payload, dict):
            anonymized_payload = self.anonymize_json_data(log.payload)
            log.payload = anonymized_payload
        
        # Anonymize error message if it contains email
        if log.error_message and original_email in log.error_message:
            log.error_message = log.error_message.replace(
                original_email,
                f"anon_{self.hash_value(original_email)}@anonymized.local"
            )
        
        log.save(update_fields=["ip_address", "user_agent", "payload", "error_message"])

    def anonymize_url(self, url: str) -> str:
        """Anonymize URL while preserving structure."""
        if not url:
            return url
        
        # Extract domain
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            # Keep domain, remove path and query
            return f"{parsed.scheme}://{parsed.netloc}/anonymized"
        except Exception:
            return "https://anonymized.local"

    def anonymize_json_data(self, data: dict) -> dict:
        """Anonymize PII fields in JSON data."""
        if not data:
            return data
        
        anonymized = {}
        pii_fields = ["email", "phone", "name", "first_name", "last_name", "address", "city"]
        
        for key, value in data.items():
            key_lower = key.lower()
            
            # Check if this is a PII field
            is_pii = any(pii in key_lower for pii in pii_fields)
            
            if is_pii and value:
                # Hash the value
                anonymized[key] = f"anon_{self.hash_value(str(value), key)[:12]}"
            elif isinstance(value, dict):
                # Recursively anonymize nested dicts
                anonymized[key] = self.anonymize_json_data(value)
            elif isinstance(value, list):
                # Anonymize list items
                anonymized[key] = [
                    self.anonymize_json_data(item) if isinstance(item, dict) else item
                    for item in value
                ]
            else:
                # Keep non-PII data
                anonymized[key] = value
        
        return anonymized

