"""
Django management command to manually expire old consents and send renewal emails.
"""
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from consent.tasks import expire_old_consents_and_send_renewal_task


class Command(BaseCommand):
    help = """
    Expire consents older than specified months and send renewal emails.
    
    Usage:
        python manage.py expire_consents
        python manage.py expire_consents --months 12
        python manage.py expire_consents --dry-run
    """
    
    def add_arguments(self, parser):
        parser.add_argument(
            "--months",
            type=int,
            default=None,
            help="Number of months after which to expire consents (default: from settings or 12)",
        )
        
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be done without actually expiring consents or sending emails",
        )
        
        parser.add_argument(
            "--async",
            action="store_true",
            help="Run as Celery task (asynchronously)",
        )
    
    def handle(self, *args, **options):
        """Execute the command."""
        expiration_months = options.get("months")
        dry_run = options.get("dry_run", False)
        run_async = options.get("async", False)
        
        if run_async:
            # Run as Celery task
            task = expire_old_consents_and_send_renewal_task.delay(
                expiration_months=expiration_months,
                dry_run=dry_run
            )
            self.stdout.write(
                self.style.SUCCESS(f"✓ Task queued: {task.id}")
            )
            self.stdout.write(
                f"Check Celery logs or task result for progress."
            )
        else:
            # Run synchronously
            self.stdout.write("Processing consent expiration...")
            if dry_run:
                self.stdout.write(self.style.WARNING("DRY RUN MODE - No changes will be made"))
            
            result = expire_old_consents_and_send_renewal_task(
                expiration_months=expiration_months,
                dry_run=dry_run
            )
            
            # Print results
            self.stdout.write("\n" + "=" * 70)
            self.stdout.write(self.style.SUCCESS("Consent Expiration Summary"))
            self.stdout.write("=" * 70)
            self.stdout.write(f"Status: {result['status']}")
            self.stdout.write(f"Message: {result['message']}")
            self.stdout.write(f"Consents Expired: {result['expired_count']}")
            self.stdout.write(self.style.SUCCESS(f"Emails Sent: {result['emails_sent']}"))
            
            if result['emails_failed'] > 0:
                self.stdout.write(self.style.ERROR(f"Emails Failed: {result['emails_failed']}"))
            
            if dry_run:
                self.stdout.write(self.style.WARNING("\nDRY RUN - No actual changes were made"))

