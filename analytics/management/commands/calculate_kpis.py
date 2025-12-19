"""
Django management command to calculate daily KPIs.

Usage:
    python manage.py calculate_kpis
    python manage.py calculate_kpis --date 2025-11-02
    python manage.py calculate_kpis --date today
"""
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.db.models import Q, Count, Sum
from datetime import date, datetime, timedelta
from decimal import Decimal
from analytics.models import DailyKPI
from leads.models import Lead
from consent.models import Consent


class Command(BaseCommand):
    help = "Calculate and store daily KPIs (leads, conversions, consent rates)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--date",
            type=str,
            default="today",
            help="Date to calculate KPIs for (YYYY-MM-DD or 'today' or 'yesterday')",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Force recalculation even if KPIs already exist for the date",
        )

    def handle(self, *args, **options):
        target_date_str = options["date"]
        force = options["force"]

        # Determine the target date
        if target_date_str.lower() == "today":
            target_date = timezone.now().date()
        elif target_date_str.lower() == "yesterday":
            target_date = timezone.now().date() - timedelta(days=1)
        else:
            try:
                target_date = date.fromisoformat(target_date_str)
            except ValueError:
                raise CommandError(
                    f"Invalid date format: {target_date_str}. Use YYYY-MM-DD, 'today', or 'yesterday'"
                )

        self.stdout.write(f"Calculating KPIs for {target_date}...")

        # Check if KPI already exists for this date
        kpi, created = DailyKPI.objects.get_or_create(date=target_date)

        if not created and not force:
            self.stdout.write(
                self.style.WARNING(
                    f"KPIs already exist for {target_date}. Use --force to recalculate."
                )
            )
            return

        # Calculate date range for the target date
        start_of_day = timezone.make_aware(
            datetime.combine(target_date, datetime.min.time())
        )
        end_of_day = timezone.make_aware(
            datetime.combine(target_date, datetime.max.time())
        )

        # 1. Calculate Total Leads (all leads up to end of day)
        total_leads = Lead.all_objects.filter(created_at__lte=end_of_day).count()

        # 2. Calculate New Leads (created on this date)
        new_leads = Lead.all_objects.filter(
            created_at__gte=start_of_day, created_at__lte=end_of_day
        ).count()

        # 3. Calculate Conversions (leads with status='converted')
        conversions = Lead.all_objects.filter(
            status="converted", updated_at__lte=end_of_day
        ).count()

        # 4. Calculate Conversion Rate
        # Conversion rate = (conversions / total_leads) * 100
        conversion_rate = Decimal("0.00")
        if total_leads > 0:
            conversion_rate = (Decimal(conversions) / Decimal(total_leads)) * Decimal("100.00")
            conversion_rate = conversion_rate.quantize(Decimal("0.01"))

        # 5. Calculate Total Consents (all consents up to end of day)
        total_consents = Consent.objects.filter(timestamp__lte=end_of_day).count()

        # 6. Calculate Granted Consents
        granted_consents = Consent.objects.filter(
            status="granted", timestamp__lte=end_of_day
        ).count()

        # 7. Calculate Consent Rate
        # Consent rate = (granted_consents / total_consents) * 100
        consent_rate = Decimal("0.00")
        if total_consents > 0:
            consent_rate = (
                Decimal(granted_consents) / Decimal(total_consents)
            ) * Decimal("100.00")
            consent_rate = consent_rate.quantize(Decimal("0.01"))

        # 8. Calculate Active Users (users with active consent)
        # Get unique users with at least one active consent
        active_user_ids = set()
        consents_up_to_date = Consent.objects.filter(timestamp__lte=end_of_day)

        for consent in consents_up_to_date:
            if consent.is_active:
                active_user_ids.add(consent.user_id)

        active_users = len(active_user_ids)

        # Update or create KPI record
        kpi.total_leads = total_leads
        kpi.new_leads = new_leads
        kpi.conversions = conversions
        kpi.conversion_rate = conversion_rate
        kpi.total_consents = total_consents
        kpi.granted_consents = granted_consents
        kpi.consent_rate = consent_rate
        kpi.active_users = active_users
        kpi.save()

        # Display results
        self.stdout.write(
            self.style.SUCCESS(f"\n✓ KPIs calculated successfully for {target_date}")
        )
        self.stdout.write(f"  Total Leads: {total_leads}")
        self.stdout.write(f"  New Leads: {new_leads}")
        self.stdout.write(f"  Conversions: {conversions}")
        self.stdout.write(f"  Conversion Rate: {conversion_rate:.2f}%")
        self.stdout.write(f"  Total Consents: {total_consents}")
        self.stdout.write(f"  Granted Consents: {granted_consents}")
        self.stdout.write(f"  Consent Rate: {consent_rate:.2f}%")
        self.stdout.write(f"  Active Users: {active_users}")

