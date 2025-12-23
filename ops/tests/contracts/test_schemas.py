"""
Contract test stubs for canonical schemas v1.
Replace with real validation against JSON schemas and sample payloads.
"""

import json
import pathlib

import pytest
import jsonschema


SCHEMA_DIR = pathlib.Path(__file__).resolve().parents[3] / "shared" / "core-domain" / "schemas" / "v1"


@pytest.mark.parametrize(
    "schema_name",
    [
        "party.json",
        "lead.json",
        "parcel.json",
        "project.json",
        "plot.json",
        "listing.json",
        "deal.json",
        "payment_schedule.json",
        "receipt.json",
        "invoice.json",
        "journal_entry.json",
        "document_pack.json",
        "task.json",
        "approval.json",
        "audit_event.json",
    ],
)
def test_schema_loads(schema_name):
    schema_path = SCHEMA_DIR / schema_name
    with schema_path.open() as f:
        schema = json.load(f)
    jsonschema.Draft7Validator.check_schema(schema)
