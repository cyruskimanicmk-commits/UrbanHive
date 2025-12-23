"""
Stub models for canonical schemas v1. Replace with generated models (e.g., pydantic or dataclasses-json) during build.
"""
from dataclasses import dataclass
from typing import Any, List, Optional


@dataclass
class Party:
    id: str
    email: Optional[str] = None
    phone: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    fingerprint: Optional[str] = None
    created_at: Optional[str] = None


@dataclass
class Lead:
    id: str
    party_id: str
    source: Optional[str] = None
    campaign: Optional[str] = None
    consent_status: Optional[str] = None
    consent_granted_at: Optional[str] = None
    created_at: Optional[str] = None


@dataclass
class Parcel:
    id: str
    project_id: str
    parcel_number: Optional[str] = None
    title_number: Optional[str] = None
    acreage: Optional[float] = None
    size_sqm: Optional[float] = None
    legal_status: Optional[str] = None
    planning_status: Optional[str] = None
    tenure: Optional[str] = None
    geojson: Any = None
    created_at: Optional[str] = None


@dataclass
class Project:
    id: str
    name: str
    county: str
    state: str
    slug: Optional[str] = None
    description: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    marketing_launch_allowed: Optional[bool] = None
    is_active: Optional[bool] = None
    created_at: Optional[str] = None


@dataclass
class Plot:
    id: str
    parcel_id: str
    plot_number: Optional[str] = None
    acreage: Optional[float] = None
    size_sqm: Optional[float] = None
    legal_status: Optional[str] = None
    planning_status: Optional[str] = None
    listing_readiness_gate_passed: Optional[bool] = None
    is_publicly_listed: Optional[bool] = None
    geojson: Any = None
    created_at: Optional[str] = None


@dataclass
class Listing:
    id: str
    plot_id: str
    public_id: str
    status: str
    visibility: str
    price: Optional[float] = None
    pricing_version: Optional[str] = None
    category: Optional[str] = None
    demand_score: Optional[float] = None
    created_at: Optional[str] = None


@dataclass
class Deal:
    id: str
    party_id: str
    plot_id: str
    listing_id: str
    deal_reference: Optional[str] = None
    total_price_kes: Optional[float] = None
    status: str = "pending"
    created_at: Optional[str] = None


@dataclass
class PaymentSchedule:
    id: str
    deal_id: str
    name: str
    deposit_percent: Optional[float] = None
    months: Optional[int] = None
    terms: Optional[List[Any]] = None
    is_active: Optional[bool] = None
    version: Optional[str] = None
    created_at: Optional[str] = None


@dataclass
class Receipt:
    id: str
    deal_id: str
    amount_kes: float
    method: str
    paid_at: str
    mpesa_receipt: Optional[str] = None
    journal_entry_id: Optional[str] = None
    created_at: Optional[str] = None


@dataclass
class Invoice:
    id: str
    party_id: str
    deal_id: Optional[str] = None
    amount_kes: float = 0.0
    tax_kes: Optional[float] = None
    status: str = "draft"
    due_date: Optional[str] = None
    journal_entry_id: Optional[str] = None
    line_items: Optional[List[Any]] = None
    created_at: Optional[str] = None


@dataclass
class JournalEntry:
    id: str
    posting_date: str
    status: str
    source_module: str
    journal_type: Optional[str] = None
    lines: Optional[List[Any]] = None
    dimensions: Any = None
    created_at: Optional[str] = None


@dataclass
class DocumentPack:
    id: str
    entity_type: str
    entity_id: str
    pack_type: str
    status: str
    documents: Optional[List[Any]] = None
    checklist_items: Optional[List[Any]] = None
    submitted_at: Optional[str] = None
    approved_at: Optional[str] = None
    created_at: Optional[str] = None


@dataclass
class Task:
    id: str
    process_type: str
    process_id: str
    task_type: str
    status: str
    assigned_to: Optional[str] = None
    due_date: Optional[str] = None
    completed_at: Optional[str] = None
    checklist_items: Optional[List[Any]] = None
    created_at: Optional[str] = None


@dataclass
class Approval:
    id: str
    request_type: str
    entity_type: str
    entity_id: str
    status: str
    requested_by: Optional[str] = None
    approved_by: Optional[str] = None
    approval_level: Optional[str] = None
    expires_at: Optional[str] = None
    created_at: Optional[str] = None


@dataclass
class AuditEvent:
    id: str
    entity_type: str
    entity_id: str
    event_type: str
    timestamp: str
    user_id: Optional[str] = None
    old_values: Any = None
    new_values: Any = None
    source_ip: Optional[str] = None
    user_agent: Optional[str] = None
    encrypted_payload: Optional[str] = None
