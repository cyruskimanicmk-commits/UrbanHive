"""
Django management command to check data quality issues.

Checks for:
- Duplicate leads (by email)
- Missing consent records (users/leads without consent)
- Invalid email addresses

Sends Slack alert if issues are found.

Usage:
    python manage.py check_data_quality
    python manage.py check_data_quality --no-slack  # Skip Slack notification
    python manage.py check_data_quality --fix-duplicates  # Auto-fix duplicate leads
"""
import os
import requests
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count, Q
from django.contrib.auth import get_user_model
from leads.models import Lead, Company
from leads.validators import validate_email
from django.core.exceptions import ValidationError

User = get_user_model()


class Command(BaseCommand):
    help = "Check data quality: duplicates, missing consents, invalid emails. Sends Slack alert if issues found."

    def add_arguments(self, parser):
        parser.add_argument(
            "--no-slack",
            action="store_true",
            help="Skip sending Slack notification",
        )
        parser.add_argument(
            "--fix-duplicates",
            action="store_true",
            help="Auto-fix duplicate leads by merging (keeps oldest, soft-deletes duplicates)",
        )
        parser.add_argument(
            "--slack-webhook-url",
            type=str,
            help="Override Slack webhook URL from environment variable",
        )

    def handle(self, *args, **options):
        no_slack = options.get("no_slack", False)
        fix_duplicates = options.get("fix_duplicates", False)
        slack_webhook_url = options.get("slack_webhook_url") or os.getenv(
            "SLACK_WEBHOOK_URL"
        )

        self.stdout.write(self.style.SUCCESS("=" * 80))
        self.stdout.write(self.style.SUCCESS("DATA QUALITY CHECK"))
        self.stdout.write(self.style.SUCCESS("=" * 80))

        issues_found = []
        summary = {}

        # 1. Check for duplicate leads
        self.stdout.write("\n" + self.style.WARNING("1. Checking for duplicate leads..."))
        duplicate_leads = self.check_duplicate_leads(fix_duplicates)
        if duplicate_leads:
            issues_found.append("duplicate_leads")
            summary["duplicate_leads"] = duplicate_leads

        # 2. Check for missing consent records
        self.stdout.write(
            "\n" + self.style.WARNING("2. Checking for missing consent records...")
        )
        missing_consents = self.check_missing_consents()
        if missing_consents:
            issues_found.append("missing_consents")
            summary["missing_consents"] = missing_consents

        # 3. Check for invalid emails
        self.stdout.write(
            "\n" + self.style.WARNING("3. Checking for invalid email addresses...")
        )
        invalid_emails = self.check_invalid_emails()
        if invalid_emails:
            issues_found.append("invalid_emails")
            summary["invalid_emails"] = invalid_emails

        # Print summary
        self.print_summary(summary)

        # Send Slack notification if issues found
        if issues_found and not no_slack:
            if slack_webhook_url:
                self.send_slack_alert(slack_webhook_url, summary, issues_found)
            else:
                self.stdout.write(
                    self.style.WARNING(
                        "\nWARNING: Issues found but SLACK_WEBHOOK_URL not configured. Skipping Slack notification."
                    )
                )

        if not issues_found:
            self.stdout.write(
                self.style.SUCCESS("\n[OK] All data quality checks passed! No issues found.")
            )
            return

        self.stdout.write(
            self.style.ERROR(
                f"\nERROR: Found {len(issues_found)} type(s) of data quality issues."
            )
        )

    def check_duplicate_leads(self, fix_duplicates=False):
        """
        Check for duplicate leads based on email address.
        Returns dict with duplicate groups.
        """
        try:
            # Find emails that appear more than once
            duplicate_emails = list(
                Lead.objects.filter(is_deleted=False)
                .values("email")
                .annotate(count=Count("id"))
                .filter(count__gt=1)
                .order_by("-count")
            )
        except Exception as e:
            # Handle case where table doesn't exist (migrations not run)
            self.stdout.write(
                self.style.WARNING(
                    f"  WARNING: Could not check duplicate leads: {str(e)}"
                )
            )
            return None

        if not duplicate_emails:
            self.stdout.write(self.style.SUCCESS("  [OK] No duplicate leads found."))
            return None

        duplicates_info = []
        total_duplicates = 0

        for dup in duplicate_emails:
            email = dup["email"]
            count = dup["count"]
            total_duplicates += count - 1  # Subtract 1 to get number of duplicates

            # Get all leads with this email
            leads = Lead.objects.filter(email=email, is_deleted=False).order_by(
                "created_at"
            )
            lead_ids = list(leads.values_list("id", flat=True))

            duplicates_info.append(
                {
                    "email": email,
                    "count": count,
                    "lead_ids": lead_ids,
                    "leads": list(leads.values("id", "name", "created_at", "status")),
                }
            )

            self.stdout.write(
                self.style.ERROR(
                    f"  [X] Found {count} leads with email: {email} (IDs: {lead_ids})"
                )
            )

            # Auto-fix if requested
            if fix_duplicates:
                self.fix_duplicate_leads(leads)

        result = {
            "total_duplicate_emails": len(duplicate_emails),
            "total_duplicate_leads": total_duplicates,
            "duplicate_groups": duplicates_info,
        }

        self.stdout.write(
            self.style.ERROR(
                f"\n  Total: {len(duplicate_emails)} duplicate email(s) affecting {total_duplicates} lead(s)"
            )
        )

        return result

    def fix_duplicate_leads(self, leads):
        """
        Fix duplicate leads by keeping the oldest and soft-deleting the rest.
        Merges data from duplicates into the kept lead.
        """
        if len(leads) <= 1:
            return

        # Keep the oldest lead
        kept_lead = leads.first()
        duplicates = leads[1:]

        self.stdout.write(
            f"    → Keeping lead ID {kept_lead.id} (oldest), soft-deleting {len(duplicates)} duplicate(s)"
        )

        # Merge data from duplicates into kept lead
        for dup in duplicates:
            # Merge notes
            if dup.notes and not kept_lead.notes:
                kept_lead.notes = dup.notes
            elif dup.notes and kept_lead.notes:
                kept_lead.notes = f"{kept_lead.notes}\n\n--- Merged from lead ID {dup.id} ---\n{dup.notes}"

            # Update status if duplicate has a better status
            status_hierarchy = {
                "converted": 5,
                "qualified": 4,
                "contacted": 3,
                "new": 1,
                "lost": 0,
            }
            if status_hierarchy.get(dup.status, 0) > status_hierarchy.get(
                kept_lead.status, 0
            ):
                kept_lead.status = dup.status

            # Update consent status if duplicate has better consent
            consent_hierarchy = {
                "granted": 3,
                "pending": 2,
                "revoked": 1,
                "expired": 0,
            }
            if consent_hierarchy.get(dup.consent_status, 0) > consent_hierarchy.get(
                kept_lead.consent_status, 0
            ):
                kept_lead.consent_status = dup.consent_status

            # Keep company/campaign if missing
            if not kept_lead.company and dup.company:
                kept_lead.company = dup.company
            if not kept_lead.campaign and dup.campaign:
                kept_lead.campaign = dup.campaign

            # Soft delete the duplicate
            dup.soft_delete()

        kept_lead.save()

    def check_missing_consents(self):
        """
        Check for users/leads that should have consent records but don't.
        Returns dict with missing consent info.
        """
        from consent.models import Consent

        missing_consents_info = {
            "users_without_consent": [],
            "leads_without_user_consent": [],
        }

        try:
            # Get all active users
            users = User.objects.filter(is_active=True)

            # Get all leads with emails
            leads_with_emails = Lead.objects.filter(
                is_deleted=False, email__isnull=False
            ).exclude(email="")

            # Check users without any consent records
            users_without_consent = users.exclude(consents__isnull=False)
            if users_without_consent.exists():
                user_info = list(
                    users_without_consent.values("id", "email", "date_joined")
                )
                missing_consents_info["users_without_consent"] = user_info

                self.stdout.write(
                    self.style.ERROR(
                        f"  [X] Found {len(user_info)} user(s) without any consent records"
                    )
                )
                for user in user_info[:10]:  # Show first 10
                    self.stdout.write(
                        f"    - User ID {user['id']}: {user['email']} (joined: {user['date_joined']})"
                    )
                if len(user_info) > 10:
                    self.stdout.write(f"    ... and {len(user_info) - 10} more")

            # Check leads that have corresponding users but no consent
            # This is a more specific check - leads that are also users
            leads_emails = set(leads_with_emails.values_list("email", flat=True))
            user_emails = set(users.values_list("email", flat=True))

            # Find leads that are also users
            lead_user_emails = leads_emails.intersection(user_emails)

            if lead_user_emails:
                # Check which of these users don't have marketing consent
                users_needing_consent = []
                for email in lead_user_emails:
                    try:
                        user = users.get(email=email)
                        has_marketing_consent = Consent.objects.filter(
                            user=user, consent_type="marketing"
                        ).exists()
                        if not has_marketing_consent:
                            lead = leads_with_emails.get(email=email)
                            users_needing_consent.append(
                                {
                                    "user_id": user.id,
                                    "email": email,
                                    "lead_id": lead.id,
                                    "lead_name": lead.name,
                                }
                            )
                    except User.DoesNotExist:
                        continue

            if users_needing_consent:
                missing_consents_info["leads_without_user_consent"] = users_needing_consent

                self.stdout.write(
                    self.style.ERROR(
                        f"  [X] Found {len(users_needing_consent)} lead(s) that are also users but lack marketing consent"
                    )
                )
                for item in users_needing_consent[:10]:  # Show first 10
                    self.stdout.write(
                        f"    - Lead ID {item['lead_id']} / User ID {item['user_id']}: {item['email']} ({item['lead_name']})"
                    )
                if len(users_needing_consent) > 10:
                    self.stdout.write(
                        f"    ... and {len(users_needing_consent) - 10} more"
                    )

            if (
                not missing_consents_info["users_without_consent"]
                and not missing_consents_info["leads_without_user_consent"]
            ):
                self.stdout.write(self.style.SUCCESS("  [OK] No missing consent records found."))
                return None

            total_missing = (
                len(missing_consents_info["users_without_consent"])
                + len(missing_consents_info["leads_without_user_consent"])
            )

            result = {
                **missing_consents_info,
                "total_missing": total_missing,
            }

            self.stdout.write(
                self.style.ERROR(f"\n  Total: {total_missing} missing consent record(s)")
            )

            return result

        except Exception as e:
            # Handle case where table doesn't exist (migrations not run)
            self.stdout.write(
                self.style.WARNING(
                    f"  WARNING: Could not check missing consents: {str(e)}"
                )
            )
            return None

    def check_invalid_emails(self):
        """
        Check for invalid email addresses in leads and companies.
        Returns dict with invalid email info.
        """
        invalid_emails_info = {"leads": [], "companies": []}

        try:
            # Check Lead emails
            leads = Lead.objects.filter(is_deleted=False).exclude(email__isnull=True).exclude(
                email=""
            )
            for lead in leads:
                try:
                    validate_email(lead.email)
                except ValidationError as e:
                    invalid_emails_info["leads"].append(
                        {
                            "id": lead.id,
                            "email": lead.email,
                            "name": lead.name,
                            "error": str(e),
                        }
                    )
                    self.stdout.write(
                        self.style.ERROR(
                            f"  [X] Lead ID {lead.id} ({lead.name}): {lead.email} - {str(e)}"
                        )
                    )

            # Check Company emails
            companies = Company.objects.filter(is_deleted=False).exclude(
                email__isnull=True
            ).exclude(email="")
            for company in companies:
                try:
                    validate_email(company.email)
                except ValidationError as e:
                    invalid_emails_info["companies"].append(
                        {
                            "id": company.id,
                            "email": company.email,
                            "name": company.name,
                            "error": str(e),
                        }
                    )
                    self.stdout.write(
                        self.style.ERROR(
                            f"  [X] Company ID {company.id} ({company.name}): {company.email} - {str(e)}"
                        )
                    )

            if not invalid_emails_info["leads"] and not invalid_emails_info["companies"]:
                self.stdout.write(
                    self.style.SUCCESS("  [OK] No invalid email addresses found.")
                )
                return None

            total_invalid = len(invalid_emails_info["leads"]) + len(
                invalid_emails_info["companies"]
            )

            result = {
                **invalid_emails_info,
                "total_invalid": total_invalid,
            }

            self.stdout.write(
                self.style.ERROR(
                    f"\n  Total: {total_invalid} invalid email address(es)"
                )
            )

            return result

        except Exception as e:
            # Handle case where table doesn't exist (migrations not run)
            self.stdout.write(
                self.style.WARNING(
                    f"  WARNING: Could not check invalid emails: {str(e)}"
                )
            )
            return None

    def print_summary(self, summary):
        """Print formatted summary of all issues."""
        if not summary:
            return

        self.stdout.write("\n" + self.style.SUCCESS("=" * 80))
        self.stdout.write(self.style.SUCCESS("SUMMARY"))
        self.stdout.write(self.style.SUCCESS("=" * 80))

        if "duplicate_leads" in summary:
            dup = summary["duplicate_leads"]
            self.stdout.write(
                f"\n🔴 DUPLICATE LEADS: {dup['total_duplicate_emails']} duplicate email(s), "
                f"{dup['total_duplicate_leads']} duplicate lead(s)"
            )

        if "missing_consents" in summary:
            missing = summary["missing_consents"]
            self.stdout.write(
                f"\n🟡 MISSING CONSENTS: {missing['total_missing']} missing consent record(s)"
            )

        if "invalid_emails" in summary:
            invalid = summary["invalid_emails"]
            self.stdout.write(
                f"\n🟠 INVALID EMAILS: {invalid['total_invalid']} invalid email address(es)"
            )

        self.stdout.write("\n" + "=" * 80)

    def send_slack_alert(self, webhook_url, summary, issues_found):
        """
        Send Slack alert with data quality issues summary.
        """
        self.stdout.write("\n📤 Sending Slack notification...")

        # Build Slack message
        blocks = [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "Data Quality Issues Detected",
                    },
                },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*{len(issues_found)} type(s) of data quality issues* found during automated check.",
                },
            },
        ]

        # Add details for each issue type
        if "duplicate_leads" in summary:
            dup = summary["duplicate_leads"]
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Duplicate Leads*\n"
                        f"• {dup['total_duplicate_emails']} duplicate email(s)\n"
                        f"• {dup['total_duplicate_leads']} duplicate lead(s)\n"
                        f"• Run with `--fix-duplicates` to auto-fix",
                    },
                }
            )

        if "missing_consents" in summary:
            missing = summary["missing_consents"]
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Missing Consent Records*\n"
                        f"• {missing['total_missing']} missing consent record(s)\n"
                        f"• {len(missing.get('users_without_consent', []))} user(s) without any consent\n"
                        f"• {len(missing.get('leads_without_user_consent', []))} lead(s) missing marketing consent",
                    },
                }
            )

        if "invalid_emails" in summary:
            invalid = summary["invalid_emails"]
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Invalid Email Addresses*\n"
                        f"• {invalid['total_invalid']} invalid email(s)\n"
                        f"• {len(invalid.get('leads', []))} in leads\n"
                        f"• {len(invalid.get('companies', []))} in companies",
                    },
                }
            )

        # Add footer
        blocks.append(
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": "Review issues in Django admin or run `python manage.py check_data_quality` for details.",
                    }
                ],
            }
        )

        payload = {"blocks": blocks}

        try:
            response = requests.post(webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            self.stdout.write(self.style.SUCCESS("[OK] Slack notification sent successfully."))
        except requests.exceptions.RequestException as e:
            self.stdout.write(
                self.style.ERROR(f"[X] Failed to send Slack notification: {str(e)}")
            )

