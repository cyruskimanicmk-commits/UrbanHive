from django.core.management.base import BaseCommand, CommandError
from datetime import datetime
from finance.tax_compliance.itax_export import ITaxExportBuilder
from finance.models import TaxInvoice


class Command(BaseCommand):
    help = "Export VAT invoices for a period in iTax CSV format"

    def add_arguments(self, parser):
        parser.add_argument("--start", required=True, help="Period start date (YYYY-MM-DD)")
        parser.add_argument("--end", required=True, help="Period end date (YYYY-MM-DD)")
        parser.add_argument(
            "--output",
            default="itax_vat_export.csv",
            help="Output CSV file path (default: itax_vat_export.csv)",
        )

    def handle(self, *args, **options):
        try:
            start_date = datetime.strptime(options["start"], "%Y-%m-%d").date()
            end_date = datetime.strptime(options["end"], "%Y-%m-%d").date()
        except ValueError as exc:
            raise CommandError(f"Invalid date format: {exc}")

        invoices = (
            TaxInvoice.objects.filter(
                invoice_date__gte=start_date,
                invoice_date__lte=end_date,
                vat_applicable=True,
            )
            .values(
                "invoice_number",
                "invoice_date",
                "customer_pin",
                "customer_name",
                "subtotal",
                "vat_amount",
            )
        )

        rows = []
        for inv in invoices:
            rows.append(
                {
                    "invoice_number": inv["invoice_number"],
                    "invoice_date": inv["invoice_date"],
                    "customer_pin": inv.get("customer_pin", ""),
                    "customer_name": inv.get("customer_name", ""),
                    "taxable_value": inv["subtotal"],
                    "vat_amount": inv["vat_amount"],
                    "zero_rated_value": 0,
                    "exempt_value": 0,
                    "supply_type": "STANDARD",
                }
            )

        builder = ITaxExportBuilder(start_date, end_date)
        csv_content = builder.to_csv_rows(builder.build_rows(rows))

        output_path = options["output"]
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(csv_content)

        self.stdout.write(self.style.SUCCESS(f"Exported {len(rows)} VAT invoices to {output_path}"))
