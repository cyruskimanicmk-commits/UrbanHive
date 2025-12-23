"""
Utilities for preparing iTax export files (KRA) for VAT/WHT returns.

This module builds a CSV-ready structure that maps internal accounts and
document data to iTax-expected columns. Hook into scheduled jobs or
manual export endpoints as needed.
"""
from typing import Iterable, Dict
from datetime import date
from decimal import Decimal


class ITaxExportBuilder:
    """
    Build an iTax-compatible dataset for VAT returns.
    Currently scaffolds the structure; integrate data fetch in caller.
    """

    VAT_COLUMNS = [
        "InvoiceNumber",
        "InvoiceDate",
        "CustomerPIN",
        "CustomerName",
        "TaxableValue",
        "VATAmount",
        "ZeroRatedValue",
        "ExemptValue",
        "SupplyType",  # STANDARD | ZERO | EXEMPT
    ]

    def __init__(self, period_start: date, period_end: date):
        self.period_start = period_start
        self.period_end = period_end

    def build_rows(self, invoices: Iterable[Dict]) -> Iterable[Dict]:
        """
        Transform invoice dicts into iTax-ready rows.

        Expected invoice keys: invoice_number, invoice_date, customer_pin,
        customer_name, taxable_value, vat_amount, zero_rated_value, exempt_value.
        """
        for inv in invoices:
            yield {
                "InvoiceNumber": inv.get("invoice_number", ""),
                "InvoiceDate": inv.get("invoice_date"),
                "CustomerPIN": inv.get("customer_pin", ""),
                "CustomerName": inv.get("customer_name", ""),
                "TaxableValue": Decimal(inv.get("taxable_value", 0)),
                "VATAmount": Decimal(inv.get("vat_amount", 0)),
                "ZeroRatedValue": Decimal(inv.get("zero_rated_value", 0)),
                "ExemptValue": Decimal(inv.get("exempt_value", 0)),
                "SupplyType": inv.get("supply_type", "STANDARD"),
            }

    @staticmethod
    def to_csv_rows(rows: Iterable[Dict]) -> str:
        """Serialize rows to CSV string (header included)."""
        import csv
        from io import StringIO

        buf = StringIO()
        writer = csv.DictWriter(buf, fieldnames=ITaxExportBuilder.VAT_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
        return buf.getvalue()
