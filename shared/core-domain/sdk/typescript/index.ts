// Stub TypeScript SDK for canonical schemas v1.
// Replace with generated types (e.g., from JSON schema) during build.

export interface Party {
  id: string;
  email?: string;
  phone?: string;
  first_name?: string;
  last_name?: string;
  fingerprint?: string;
  created_at?: string;
}

export interface Lead {
  id: string;
  party_id: string;
  source?: string;
  campaign?: string;
  consent_status?: "granted" | "denied" | "expired";
  consent_granted_at?: string;
  created_at?: string;
}

export interface Parcel {
  id: string;
  project_id: string;
  parcel_number?: string;
  title_number?: string;
  acreage?: number;
  size_sqm?: number;
  legal_status?: string;
  planning_status?: string;
  tenure?: string;
  geojson?: any;
  created_at?: string;
}

export interface Project {
  id: string;
  name: string;
  county: string;
  state: "active" | "paused" | "closed" | "terminated" | "archived";
  slug?: string;
  description?: string;
  latitude?: number;
  longitude?: number;
  marketing_launch_allowed?: boolean;
  is_active?: boolean;
  created_at?: string;
}

export interface Plot {
  id: string;
  parcel_id: string;
  plot_number?: string;
  acreage?: number;
  size_sqm?: number;
  legal_status?: string;
  planning_status?: string;
  listing_readiness_gate_passed?: boolean;
  is_publicly_listed?: boolean;
  geojson?: any;
  created_at?: string;
}

export interface Listing {
  id: string;
  plot_id: string;
  public_id: string;
  status: "draft" | "ready_review" | "approved" | "published" | "unpublished" | "expired" | "retired";
  visibility: "public" | "internal" | "archived";
  price?: number;
  pricing_version?: string;
  category?: string;
  demand_score?: number;
  created_at?: string;
}

export interface Deal {
  id: string;
  party_id: string;
  plot_id: string;
  listing_id: string;
  deal_reference?: string;
  total_price_kes?: number;
  status: "pending" | "active" | "completed" | "cancelled";
  created_at?: string;
}

export interface PaymentSchedule {
  id: string;
  deal_id: string;
  name: string;
  deposit_percent?: number;
  months?: number;
  terms?: any[];
  is_active?: boolean;
  version?: string;
  created_at?: string;
}

export interface Receipt {
  id: string;
  deal_id: string;
  amount_kes: number;
  method: "mpesa" | "bank" | "cash";
  paid_at: string;
  mpesa_receipt?: string;
  journal_entry_id?: string;
  created_at?: string;
}

export interface Invoice {
  id: string;
  party_id: string;
  deal_id?: string;
  amount_kes: number;
  tax_kes?: number;
  status: "draft" | "sent" | "paid" | "overdue";
  due_date?: string;
  journal_entry_id?: string;
  line_items?: any[];
  created_at?: string;
}

export interface JournalEntryLine {
  account: string;
  debit?: number;
  credit?: number;
  dimensions?: any;
}

export interface JournalEntry {
  id: string;
  posting_date: string;
  status: "draft" | "posted" | "reversed";
  source_module: "rems" | "afms";
  journal_type?: string;
  lines?: JournalEntryLine[];
  dimensions?: any;
  created_at?: string;
}

export interface DocumentPack {
  id: string;
  entity_type: string;
  entity_id: string;
  pack_type: string;
  status: "draft" | "submitted" | "approved" | "rejected";
  documents?: any[];
  checklist_items?: any[];
  submitted_at?: string;
  approved_at?: string;
  created_at?: string;
}

export interface Task {
  id: string;
  process_type: string;
  process_id: string;
  task_type: string;
  status: "pending" | "in_progress" | "completed";
  assigned_to?: string;
  due_date?: string;
  completed_at?: string;
  checklist_items?: any[];
  created_at?: string;
}

export interface Approval {
  id: string;
  request_type: string;
  entity_type: string;
  entity_id: string;
  status: "pending" | "approved" | "rejected";
  requested_by?: string;
  approved_by?: string;
  approval_level?: "admin1" | "admin2" | "dual_control";
  expires_at?: string;
  created_at?: string;
}

export interface AuditEvent {
  id: string;
  entity_type: string;
  entity_id: string;
  event_type: string;
  timestamp: string;
  user_id?: string;
  old_values?: any;
  new_values?: any;
  source_ip?: string;
  user_agent?: string;
  encrypted_payload?: string;
}
