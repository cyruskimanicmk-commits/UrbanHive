"""
Django management command to export leads and events to CSV and upload to Google BigQuery.

This command:
- Exports all leads to CSV
- Exports all events to CSV
- Uploads CSV files to Google BigQuery
- Creates/updates BigQuery tables if needed

Usage:
    python manage.py sync_to_bigquery
    python manage.py sync_to_bigquery --project-id my-project --dataset-id my_dataset
    python manage.py sync_to_bigquery --leads-only
    python manage.py sync_to_bigquery --events-only
    python manage.py sync_to_bigquery --keep-csv  # Don't delete CSV files after upload
"""
import os
import csv
import json
import tempfile
import logging
from datetime import datetime
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.db.models import Q
from leads.models import Lead, Company, Campaign
from analytics.models import Event

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Export leads and events to CSV and upload to Google BigQuery"

    def add_arguments(self, parser):
        parser.add_argument(
            "--project-id",
            type=str,
            help="Google Cloud Project ID (overrides GOOGLE_CLOUD_PROJECT_ID env var)",
        )
        parser.add_argument(
            "--dataset-id",
            type=str,
            help="BigQuery Dataset ID (overrides GOOGLE_CLOUD_DATASET_ID env var)",
        )
        parser.add_argument(
            "--leads-only",
            action="store_true",
            help="Only sync leads (skip events)",
        )
        parser.add_argument(
            "--events-only",
            action="store_true",
            help="Only sync events (skip leads)",
        )
        parser.add_argument(
            "--keep-csv",
            action="store_true",
            help="Keep CSV files after upload (default: delete)",
        )
        parser.add_argument(
            "--credentials-path",
            type=str,
            help="Path to Google Cloud service account JSON file",
        )

    def handle(self, *args, **options):
        project_id = options.get("project_id") or os.getenv("GOOGLE_CLOUD_PROJECT_ID")
        dataset_id = options.get("dataset_id") or os.getenv("GOOGLE_CLOUD_DATASET_ID")
        leads_only = options.get("leads_only", False)
        events_only = options.get("events_only", False)
        keep_csv = options.get("keep_csv", False)
        credentials_path = options.get("credentials_path") or os.getenv(
            "GOOGLE_APPLICATION_CREDENTIALS"
        )

        if not project_id or not dataset_id:
            raise CommandError(
                "Google Cloud Project ID and Dataset ID are required. "
                "Set GOOGLE_CLOUD_PROJECT_ID and GOOGLE_CLOUD_DATASET_ID environment variables "
                "or use --project-id and --dataset-id flags."
            )

        self.stdout.write(self.style.SUCCESS("=" * 80))
        self.stdout.write(self.style.SUCCESS("BIGQUERY SYNC"))
        self.stdout.write(self.style.SUCCESS("=" * 80))
        self.stdout.write(f"Project ID: {project_id}")
        self.stdout.write(f"Dataset ID: {dataset_id}")

        try:
            # Initialize BigQuery client
            from google.cloud import bigquery
            from google.oauth2 import service_account
            
            bigquery_module = bigquery  # Keep reference for later use

            if credentials_path and os.path.exists(credentials_path):
                credentials = service_account.Credentials.from_service_account_file(
                    credentials_path
                )
                client = bigquery.Client(credentials=credentials, project=project_id)
                self.stdout.write(f"Using credentials from: {credentials_path}")
            else:
                # Use default credentials (from environment or gcloud auth)
                client = bigquery.Client(project=project_id)
                self.stdout.write("Using default Google Cloud credentials")

        except ImportError:
            raise CommandError(
                "google-cloud-bigquery is not installed. "
                "Install it with: pip install google-cloud-bigquery"
            )
        except Exception as e:
            raise CommandError(f"Failed to initialize BigQuery client: {str(e)}")

        # Create temporary directory for CSV files
        temp_dir = tempfile.mkdtemp(prefix="bigquery_sync_")
        self.stdout.write(f"\nTemporary directory: {temp_dir}")

        try:
            results = {"leads": None, "events": None}

            # Sync leads
            if not events_only:
                self.stdout.write("\n" + self.style.WARNING("1. Exporting leads to CSV..."))
                leads_csv_path = os.path.join(temp_dir, "leads.csv")
                leads_count = self.export_leads_to_csv(leads_csv_path)

                if leads_count > 0:
                    self.stdout.write(
                        self.style.SUCCESS(f"  [OK] Exported {leads_count} leads to CSV")
                    )

                    self.stdout.write("\n" + self.style.WARNING("2. Uploading leads to BigQuery..."))
                    leads_result = self.upload_to_bigquery(
                        client=client,
                        project_id=project_id,
                        dataset_id=dataset_id,
                        csv_path=leads_csv_path,
                        table_id="leads",
                        schema=self.get_leads_schema(),
                    )

                    if leads_result["success"]:
                        self.stdout.write(
                            self.style.SUCCESS(
                                f"  [OK] Uploaded {leads_result['rows']} leads to BigQuery table: {leads_result['table_id']}"
                            )
                        )
                        results["leads"] = leads_result
                    else:
                        self.stdout.write(
                            self.style.ERROR(f"  [X] Failed to upload leads: {leads_result['error']}")
                        )
                else:
                    self.stdout.write(self.style.WARNING("  [WARNING] No leads found to export"))

            # Sync events
            if not leads_only:
                self.stdout.write("\n" + self.style.WARNING("3. Exporting events to CSV..."))
                events_csv_path = os.path.join(temp_dir, "events.csv")
                events_count = self.export_events_to_csv(events_csv_path)

                if events_count > 0:
                    self.stdout.write(
                        self.style.SUCCESS(f"  [OK] Exported {events_count} events to CSV")
                    )

                    self.stdout.write("\n" + self.style.WARNING("4. Uploading events to BigQuery..."))
                    events_result = self.upload_to_bigquery(
                        client=client,
                        project_id=project_id,
                        dataset_id=dataset_id,
                        csv_path=events_csv_path,
                        table_id="events",
                        schema=self.get_events_schema(),
                    )

                    if events_result["success"]:
                        self.stdout.write(
                            self.style.SUCCESS(
                                f"  [OK] Uploaded {events_result['rows']} events to BigQuery table: {events_result['table_id']}"
                            )
                        )
                        results["events"] = events_result
                    else:
                        self.stdout.write(
                            self.style.ERROR(f"  [X] Failed to upload events: {events_result['error']}")
                        )
                else:
                    self.stdout.write(self.style.WARNING("  [WARNING] No events found to export"))

            # Summary
            self.stdout.write("\n" + self.style.SUCCESS("=" * 80))
            self.stdout.write(self.style.SUCCESS("SYNC SUMMARY"))
            self.stdout.write(self.style.SUCCESS("=" * 80))

            if results["leads"]:
                self.stdout.write(
                    f"Leads: {results['leads']['rows']} rows uploaded to {results['leads']['table_id']}"
                )
            if results["events"]:
                self.stdout.write(
                    f"Events: {results['events']['rows']} rows uploaded to {results['events']['table_id']}"
                )

            # Cleanup CSV files unless --keep-csv flag is set
            if not keep_csv:
                self.stdout.write(f"\nCleaning up temporary files in: {temp_dir}")
                import shutil

                try:
                    shutil.rmtree(temp_dir)
                    self.stdout.write(self.style.SUCCESS("  [OK] Temporary files deleted"))
                except Exception as e:
                    self.stdout.write(
                        self.style.WARNING(f"  [WARNING] Failed to delete temp files: {str(e)}")
                    )
            else:
                self.stdout.write(
                    self.style.WARNING(f"\nCSV files kept in: {temp_dir}")
                )

        except Exception as e:
            logger.error(f"Error in BigQuery sync: {str(e)}", exc_info=True)
            raise CommandError(f"Sync failed: {str(e)}")

    def export_leads_to_csv(self, csv_path: str) -> int:
        """Export all leads to CSV file."""
        leads = Lead.all_objects.all().select_related("company", "campaign")

        if not leads.exists():
            return 0

        fieldnames = [
            "id",
            "name",
            "email",
            "phone",
            "company_name",
            "company_id",
            "campaign_name",
            "campaign_id",
            "lead_source",
            "consent_status",
            "status",
            "notes",
            "hubspot_contact_id",
            "synced_to_hubspot",
            "hubspot_synced_at",
            "created_at",
            "updated_at",
            "is_deleted",
            "deleted_at",
        ]

        with open(csv_path, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            for lead in leads:
                row = {
                    "id": lead.id,
                    "name": lead.name or "",
                    "email": lead.email or "",
                    "phone": lead.phone or "",
                    "company_name": lead.company.name if lead.company else "",
                    "company_id": lead.company.id if lead.company else "",
                    "campaign_name": lead.campaign.name if lead.campaign else "",
                    "campaign_id": lead.campaign.id if lead.campaign else "",
                    "lead_source": lead.lead_source or "",
                    "consent_status": lead.consent_status or "",
                    "status": lead.status or "",
                    "notes": lead.notes or "",
                    "hubspot_contact_id": lead.hubspot_contact_id or "",
                    "synced_to_hubspot": "true" if lead.synced_to_hubspot else "false",
                    "hubspot_synced_at": (
                        lead.hubspot_synced_at.isoformat() if lead.hubspot_synced_at else ""
                    ),
                    "created_at": lead.created_at.isoformat() if lead.created_at else "",
                    "updated_at": lead.updated_at.isoformat() if lead.updated_at else "",
                    "is_deleted": "true" if lead.is_deleted else "false",
                    "deleted_at": (
                        lead.deleted_at.isoformat() if lead.deleted_at else ""
                    ),
                }
                writer.writerow(row)

        return leads.count()

    def export_events_to_csv(self, csv_path: str) -> int:
        """Export all events to CSV file."""
        events = Event.objects.all().select_related("user")

        if not events.exists():
            return 0

        fieldnames = [
            "id",
            "session_id",
            "event_name",
            "event_type",
            "user_id",
            "user_email",
            "url",
            "path",
            "referrer",
            "user_agent",
            "ip_address",
            "device_type",
            "browser",
            "os",
            "event_properties",
            "timestamp",
        ]

        with open(csv_path, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            for event in events:
                # Convert event_properties JSON to string
                event_properties_str = ""
                if event.event_properties:
                    try:
                        event_properties_str = json.dumps(event.event_properties)
                    except (TypeError, ValueError):
                        event_properties_str = str(event.event_properties)

                # Get event ID - check if it exists
                event_id = ""
                try:
                    event_id = event.pk if hasattr(event, "pk") else event.id
                except (AttributeError, ValueError):
                    pass
                
                row = {
                    "id": event_id,
                    "session_id": event.session_id or "",
                    "event_name": event.event_name or "",
                    "event_type": event.event_type or "",
                    "user_id": event.user.id if event.user else "",
                    "user_email": event.user.email if event.user else "",
                    "url": event.url or "",
                    "path": event.path or "",
                    "referrer": event.referrer or "",
                    "user_agent": event.user_agent or "",
                    "ip_address": str(event.ip_address) if event.ip_address else "",
                    "device_type": event.device_type or "",
                    "browser": event.browser or "",
                    "os": event.os or "",
                    "event_properties": event_properties_str,
                    "timestamp": event.timestamp.isoformat() if event.timestamp else "",
                }
                writer.writerow(row)

        return events.count()

    def get_leads_schema(self):
        """Define BigQuery schema for leads table."""
        from google.cloud.bigquery import SchemaField

        return [
            SchemaField("id", "INTEGER", mode="REQUIRED"),
            SchemaField("name", "STRING", mode="NULLABLE"),
            SchemaField("email", "STRING", mode="NULLABLE"),
            SchemaField("phone", "STRING", mode="NULLABLE"),
            SchemaField("company_name", "STRING", mode="NULLABLE"),
            SchemaField("company_id", "INTEGER", mode="NULLABLE"),
            SchemaField("campaign_name", "STRING", mode="NULLABLE"),
            SchemaField("campaign_id", "INTEGER", mode="NULLABLE"),
            SchemaField("lead_source", "STRING", mode="NULLABLE"),
            SchemaField("consent_status", "STRING", mode="NULLABLE"),
            SchemaField("status", "STRING", mode="NULLABLE"),
            SchemaField("notes", "STRING", mode="NULLABLE"),
            SchemaField("hubspot_contact_id", "STRING", mode="NULLABLE"),
            SchemaField("synced_to_hubspot", "BOOLEAN", mode="NULLABLE"),
            SchemaField("hubspot_synced_at", "TIMESTAMP", mode="NULLABLE"),
            SchemaField("created_at", "TIMESTAMP", mode="NULLABLE"),
            SchemaField("updated_at", "TIMESTAMP", mode="NULLABLE"),
            SchemaField("is_deleted", "BOOLEAN", mode="NULLABLE"),
            SchemaField("deleted_at", "TIMESTAMP", mode="NULLABLE"),
        ]

    def get_events_schema(self):
        """Define BigQuery schema for events table."""
        from google.cloud.bigquery import SchemaField

        return [
            SchemaField("id", "INTEGER", mode="NULLABLE"),
            SchemaField("session_id", "STRING", mode="NULLABLE"),
            SchemaField("event_name", "STRING", mode="NULLABLE"),
            SchemaField("event_type", "STRING", mode="NULLABLE"),
            SchemaField("user_id", "INTEGER", mode="NULLABLE"),
            SchemaField("user_email", "STRING", mode="NULLABLE"),
            SchemaField("url", "STRING", mode="NULLABLE"),
            SchemaField("path", "STRING", mode="NULLABLE"),
            SchemaField("referrer", "STRING", mode="NULLABLE"),
            SchemaField("user_agent", "STRING", mode="NULLABLE"),
            SchemaField("ip_address", "STRING", mode="NULLABLE"),
            SchemaField("device_type", "STRING", mode="NULLABLE"),
            SchemaField("browser", "STRING", mode="NULLABLE"),
            SchemaField("os", "STRING", mode="NULLABLE"),
            SchemaField("event_properties", "STRING", mode="NULLABLE"),  # JSON stored as string
            SchemaField("timestamp", "TIMESTAMP", mode="NULLABLE"),
        ]

    def upload_to_bigquery(
        self,
        client,
        project_id: str,
        dataset_id: str,
        csv_path: str,
        table_id: str,
        schema,
    ) -> dict:
        """
        Upload CSV file to BigQuery table.
        
        Args:
            client: BigQuery client instance
            project_id: Google Cloud project ID
            dataset_id: BigQuery dataset ID
            csv_path: Path to CSV file
            table_id: BigQuery table ID
            schema: Table schema definition
            
        Returns:
            dict: Result with success status, rows count, and table reference
        """
        try:
            # Create dataset if it doesn't exist
            dataset_ref = client.dataset(dataset_id)
            try:
                client.get_dataset(dataset_ref)
                self.stdout.write(f"  Dataset '{dataset_id}' already exists")
            except Exception:
                self.stdout.write(f"  Creating dataset '{dataset_id}'...")
                from google.cloud import bigquery
                dataset = bigquery.Dataset(dataset_ref)
                dataset.location = os.getenv("GOOGLE_CLOUD_REGION", "US")
                dataset = client.create_dataset(dataset, exists_ok=True)
                self.stdout.write(
                    self.style.SUCCESS(f"  [OK] Created dataset '{dataset_id}'")
                )

            # Create or update table
            from google.cloud import bigquery
            table_ref = dataset_ref.table(table_id)
            job_config = bigquery.LoadJobConfig(
                source_format=bigquery.SourceFormat.CSV,
                skip_leading_rows=1,  # Skip header row
                autodetect=False,  # Use provided schema
                schema=schema,
                write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,  # Replace existing data
            )

            # Upload CSV file
            with open(csv_path, "rb") as source_file:
                job = client.load_table_from_file(
                    source_file, table_ref, job_config=job_config
                )

            # Wait for job to complete
            self.stdout.write(f"  Uploading to BigQuery (this may take a while)...")
            job.result()

            # Get uploaded rows count
            table = client.get_table(table_ref)
            rows_count = table.num_rows

            return {
                "success": True,
                "rows": rows_count,
                "table_id": f"{project_id}.{dataset_id}.{table_id}",
                "job_id": job.job_id,
            }

        except Exception as e:
            logger.error(f"Failed to upload to BigQuery: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "table_id": f"{project_id}.{dataset_id}.{table_id}",
            }

