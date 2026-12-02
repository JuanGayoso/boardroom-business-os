"""SQLite persistence for the local-first MVP."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Iterator

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS parties (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('client', 'supplier', 'professional', 'other')),
    name TEXT NOT NULL,
    tax_id TEXT,
    country_code TEXT NOT NULL DEFAULT 'PE',
    email TEXT,
    phone TEXT,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_parties_tax_id ON parties(tax_id);

CREATE TABLE IF NOT EXISTS opportunities (
    id TEXT PRIMARY KEY,
    party_id TEXT NOT NULL REFERENCES parties(id),
    name TEXT NOT NULL,
    service_line TEXT,
    fee_amount TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (length(currency) = 3),
    probability TEXT NOT NULL,
    expected_close_date TEXT,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'won', 'lost', 'withdrawn')),
    next_action TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    CHECK (CAST(fee_amount AS NUMERIC) >= 0),
    CHECK (CAST(probability AS NUMERIC) >= 0 AND CAST(probability AS NUMERIC) <= 1)
);
CREATE INDEX IF NOT EXISTS idx_opportunities_status ON opportunities(status);

CREATE TABLE IF NOT EXISTS contracts (
    id TEXT PRIMARY KEY,
    opportunity_id TEXT NOT NULL UNIQUE REFERENCES opportunities(id),
    party_id TEXT NOT NULL REFERENCES parties(id),
    signed_amount TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (length(currency) = 3),
    signed_date TEXT,
    fee_model TEXT NOT NULL DEFAULT 'fixed',
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('draft', 'active', 'completed', 'terminated')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    CHECK (CAST(signed_amount AS NUMERIC) >= 0)
);

CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    contract_id TEXT NOT NULL UNIQUE REFERENCES contracts(id),
    name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'planned' CHECK (status IN ('planned', 'active', 'on_hold', 'completed', 'cancelled')),
    start_date TEXT,
    end_date TEXT,
    project_manager TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS milestones (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id),
    name TEXT NOT NULL,
    due_date TEXT,
    fee_amount TEXT,
    currency TEXT,
    status TEXT NOT NULL DEFAULT 'planned' CHECK (status IN ('planned', 'in_progress', 'accepted', 'billed', 'paid')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    issuer_tax_id TEXT NOT NULL,
    receiver_tax_id TEXT,
    document_type TEXT NOT NULL,
    series TEXT NOT NULL,
    number TEXT NOT NULL,
    issue_date TEXT,
    due_date TEXT,
    currency TEXT NOT NULL CHECK (length(currency) = 3),
    exchange_rate TEXT,
    taxable_base TEXT,
    igv_amount TEXT,
    total_amount TEXT NOT NULL,
    project_id TEXT REFERENCES projects(id),
    import_state TEXT NOT NULL DEFAULT 'needs_review'
        CHECK (import_state IN ('received', 'parsed', 'needs_review', 'approved', 'rejected', 'failed', 'duplicate')),
    source_file_sha256 TEXT,
    source_file_path TEXT,
    parser_name TEXT,
    parser_version TEXT,
    reviewed_by TEXT,
    reviewed_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE (issuer_tax_id, document_type, series, number),
    CHECK (CAST(total_amount AS NUMERIC) >= 0)
);

CREATE TABLE IF NOT EXISTS tax_rules (
    id TEXT PRIMARY KEY,
    rule_type TEXT NOT NULL CHECK (rule_type IN ('igv', 'export_service', 'detraction_spot', 'fourth_category_withholding', 'exchange_rate', 'other')),
    operation_code TEXT,
    rate TEXT,
    threshold TEXT,
    base_definition TEXT,
    effective_from TEXT,
    effective_to TEXT,
    source_url TEXT,
    verified_at TEXT,
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'verified', 'approved', 'inactive')),
    approved_by TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    CHECK (effective_to IS NULL OR effective_from IS NULL OR effective_to >= effective_from)
);
CREATE INDEX IF NOT EXISTS idx_tax_rules_type_dates ON tax_rules(rule_type, status, effective_from, effective_to);

CREATE TABLE IF NOT EXISTS audit_events (
    id TEXT PRIMARY KEY,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    detail_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_events(entity_type, entity_id);

CREATE TABLE IF NOT EXISTS financial_items (
    id TEXT PRIMARY KEY,
    direction TEXT NOT NULL CHECK (direction IN ('receivable', 'payable')),
    party_id TEXT NOT NULL REFERENCES parties(id),
    document_id TEXT UNIQUE REFERENCES documents(id),
    project_id TEXT REFERENCES projects(id),
    description TEXT NOT NULL,
    amount TEXT NOT NULL,
    open_balance TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (length(currency) = 3),
    due_date TEXT,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'partial', 'settled', 'void')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    CHECK (CAST(amount AS NUMERIC) >= 0),
    CHECK (CAST(open_balance AS NUMERIC) >= 0)
);
CREATE INDEX IF NOT EXISTS idx_financial_items_due ON financial_items(direction, status, due_date);

CREATE TABLE IF NOT EXISTS cash_transactions (
    id TEXT PRIMARY KEY,
    direction TEXT NOT NULL CHECK (direction IN ('receipt', 'payment')),
    transaction_date TEXT NOT NULL,
    amount TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (length(currency) = 3),
    reference TEXT,
    bank_account_label TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    CHECK (CAST(amount AS NUMERIC) > 0)
);

CREATE TABLE IF NOT EXISTS payment_allocations (
    id TEXT PRIMARY KEY,
    transaction_id TEXT NOT NULL REFERENCES cash_transactions(id),
    financial_item_id TEXT NOT NULL REFERENCES financial_items(id),
    amount TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    CHECK (CAST(amount AS NUMERIC) > 0)
);
CREATE INDEX IF NOT EXISTS idx_payment_alloc_item ON payment_allocations(financial_item_id);

CREATE TABLE IF NOT EXISTS time_entries (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id),
    professional_name TEXT NOT NULL,
    work_date TEXT NOT NULL,
    activity TEXT,
    hours TEXT NOT NULL,
    cost_rate TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (length(currency) = 3),
    approval_status TEXT NOT NULL DEFAULT 'pending' CHECK (approval_status IN ('pending', 'approved', 'rejected')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    CHECK (CAST(hours AS NUMERIC) > 0),
    CHECK (CAST(cost_rate AS NUMERIC) >= 0)
);

CREATE TABLE IF NOT EXISTS project_costs (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id),
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    vendor_party_id TEXT REFERENCES parties(id),
    amount TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (length(currency) = 3),
    incurred_date TEXT,
    approval_status TEXT NOT NULL DEFAULT 'pending' CHECK (approval_status IN ('pending', 'approved', 'rejected')),
    source_document_id TEXT REFERENCES documents(id),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    CHECK (CAST(amount AS NUMERIC) >= 0)
);

CREATE TABLE IF NOT EXISTS detraction_records (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL UNIQUE REFERENCES documents(id),
    operation_code TEXT NOT NULL,
    rule_reference TEXT,
    rate TEXT NOT NULL,
    base_amount TEXT NOT NULL,
    expected_amount TEXT NOT NULL,
    deposited_amount TEXT,
    deposit_date TEXT,
    constancia_number TEXT,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'deposited', 'review_required')),
    reviewed_by TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS fee_receipt_details (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL UNIQUE REFERENCES documents(id),
    gross_amount TEXT NOT NULL,
    withholding_amount TEXT NOT NULL,
    net_amount TEXT NOT NULL,
    withholding_rule_reference TEXT,
    reviewed_by TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS service_tax_assessments (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL UNIQUE REFERENCES documents(id),
    classification TEXT NOT NULL CHECK (classification IN ('local_taxable', 'export_candidate', 'exempt', 'unaffected', 'pending_review')),
    rationale TEXT NOT NULL,
    evidence_reference TEXT,
    status TEXT NOT NULL DEFAULT 'needs_review' CHECK (status IN ('needs_review', 'approved', 'rejected')),
    reviewed_by TEXT,
    reviewed_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);



CREATE TABLE IF NOT EXISTS agent_runs (
    id TEXT PRIMARY KEY,
    workflow_key TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('running', 'completed', 'partial', 'failed')),
    question TEXT,
    data_cutoff TEXT NOT NULL,
    provider_name TEXT,
    model_name TEXT,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    result_json TEXT,
    error TEXT
);
CREATE INDEX IF NOT EXISTS idx_agent_runs_workflow_date ON agent_runs(workflow_key, started_at);

CREATE TABLE IF NOT EXISTS agent_task_runs (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES agent_runs(id),
    agent_id TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('running', 'completed', 'failed')),
    input_json TEXT NOT NULL,
    output_text TEXT,
    error TEXT,
    started_at TEXT NOT NULL,
    finished_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_agent_tasks_run ON agent_task_runs(run_id, agent_id);

CREATE TABLE IF NOT EXISTS company_memory (
    id TEXT PRIMARY KEY,
    scope TEXT NOT NULL CHECK (scope IN ('company', 'project')),
    scope_id TEXT,
    memory_key TEXT NOT NULL,
    content TEXT NOT NULL,
    source_reference TEXT,
    confidence TEXT NOT NULL DEFAULT 'medium' CHECK (confidence IN ('low', 'medium', 'high')),
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected', 'expired')),
    created_by TEXT NOT NULL,
    approved_by TEXT,
    expires_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    CHECK ((scope = 'company' AND scope_id IS NULL) OR (scope = 'project' AND scope_id IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS idx_company_memory_scope ON company_memory(scope, scope_id, status);

CREATE TABLE IF NOT EXISTS decisions (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    question TEXT NOT NULL,
    decision_text TEXT,
    rationale TEXT,
    owner TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'proposed' CHECK (status IN ('proposed', 'approved', 'rejected', 'deferred')),
    source_run_id TEXT REFERENCES agent_runs(id),
    review_date TEXT,
    reviewed_by TEXT,
    reviewed_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_decisions_status ON decisions(status, created_at);

CREATE TABLE IF NOT EXISTS action_items (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT,
    owner TEXT NOT NULL,
    due_date TEXT,
    status TEXT NOT NULL DEFAULT 'proposed' CHECK (status IN ('proposed', 'approved', 'in_progress', 'done', 'rejected', 'cancelled')),
    decision_id TEXT REFERENCES decisions(id),
    source_run_id TEXT REFERENCES agent_runs(id),
    approved_by TEXT,
    approved_at TEXT,
    completed_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_action_items_status_due ON action_items(status, due_date);


CREATE TABLE IF NOT EXISTS tax_review_imports (
    id TEXT PRIMARY KEY,
    package_id TEXT NOT NULL,
    schema_version TEXT NOT NULL,
    tax_year INTEGER NOT NULL,
    imported_by TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('partial_review', 'requires_attention', 'accountant_review_recorded')),
    package_json TEXT NOT NULL,
    reviewed_items INTEGER NOT NULL DEFAULT 0,
    pending_items INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_tax_review_import_package ON tax_review_imports(package_id, created_at);

CREATE TABLE IF NOT EXISTS tax_review_import_items (
    id TEXT PRIMARY KEY,
    import_id TEXT NOT NULL REFERENCES tax_review_imports(id),
    parameter_id TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('approved', 'approved_with_changes', 'rejected', 'needs_more_information')),
    proposed_value_json TEXT NOT NULL,
    corrected_value_json TEXT,
    corrected_applicability TEXT,
    comments TEXT,
    reviewer TEXT NOT NULL,
    review_date TEXT NOT NULL,
    replacement_source_url TEXT,
    item_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(import_id, parameter_id)
);
CREATE INDEX IF NOT EXISTS idx_tax_review_items_decision ON tax_review_import_items(import_id, decision);


CREATE TABLE IF NOT EXISTS proposals (
    id TEXT PRIMARY KEY,
    opportunity_id TEXT NOT NULL REFERENCES opportunities(id),
    version INTEGER NOT NULL,
    proposal_code TEXT,
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'submitted', 'accepted', 'rejected', 'withdrawn', 'superseded')),
    fee_amount TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (length(currency) = 3),
    scope_text TEXT,
    assumptions_text TEXT,
    exclusions_text TEXT,
    submitted_at TEXT,
    decided_at TEXT,
    win_loss_reason TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(opportunity_id, version),
    CHECK (CAST(fee_amount AS NUMERIC) >= 0)
);
CREATE INDEX IF NOT EXISTS idx_proposals_opportunity ON proposals(opportunity_id, version);

CREATE TABLE IF NOT EXISTS crm_activities (
    id TEXT PRIMARY KEY,
    party_id TEXT REFERENCES parties(id),
    opportunity_id TEXT REFERENCES opportunities(id),
    project_id TEXT REFERENCES projects(id),
    activity_type TEXT NOT NULL CHECK (activity_type IN ('call', 'meeting', 'email', 'site_visit', 'proposal', 'follow_up', 'note', 'other')),
    occurred_at TEXT NOT NULL,
    summary TEXT NOT NULL,
    owner TEXT NOT NULL,
    next_action TEXT,
    next_action_due TEXT,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'done', 'cancelled')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    CHECK (party_id IS NOT NULL OR opportunity_id IS NOT NULL OR project_id IS NOT NULL)
);
CREATE INDEX IF NOT EXISTS idx_crm_activities_date ON crm_activities(occurred_at);
CREATE INDEX IF NOT EXISTS idx_crm_activities_next_due ON crm_activities(status, next_action_due);

CREATE TABLE IF NOT EXISTS contract_changes (
    id TEXT PRIMARY KEY,
    contract_id TEXT NOT NULL REFERENCES contracts(id),
    change_number INTEGER NOT NULL,
    description TEXT NOT NULL,
    amount_delta TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (length(currency) = 3),
    status TEXT NOT NULL DEFAULT 'proposed' CHECK (status IN ('proposed', 'approved', 'rejected', 'signed')),
    requested_date TEXT,
    approved_by TEXT,
    approved_at TEXT,
    signed_date TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(contract_id, change_number)
);
CREATE INDEX IF NOT EXISTS idx_contract_changes_status ON contract_changes(contract_id, status);

CREATE TABLE IF NOT EXISTS billing_events (
    id TEXT PRIMARY KEY,
    milestone_id TEXT NOT NULL UNIQUE REFERENCES milestones(id),
    financial_item_id TEXT NOT NULL UNIQUE REFERENCES financial_items(id),
    project_id TEXT NOT NULL REFERENCES projects(id),
    event_date TEXT NOT NULL,
    amount TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (length(currency) = 3),
    status TEXT NOT NULL DEFAULT 'billed' CHECK (status IN ('billed', 'paid', 'cancelled')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS exchange_rates (
    id TEXT PRIMARY KEY,
    from_currency TEXT NOT NULL CHECK (length(from_currency) = 3),
    to_currency TEXT NOT NULL CHECK (length(to_currency) = 3),
    rate_date TEXT NOT NULL,
    rate TEXT NOT NULL,
    rate_type TEXT NOT NULL CHECK (rate_type IN ('accounting', 'tax', 'transaction', 'closing', 'custom')),
    source TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    verified_by TEXT,
    verified_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(from_currency, to_currency, rate_date, rate_type, source),
    CHECK (CAST(rate AS NUMERIC) > 0),
    CHECK (from_currency <> to_currency)
);
CREATE INDEX IF NOT EXISTS idx_exchange_rates_lookup ON exchange_rates(from_currency, to_currency, rate_type, rate_date, status);


CREATE TABLE IF NOT EXISTS accounts (
    id TEXT PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    account_class TEXT NOT NULL,
    parent_code TEXT,
    description TEXT,
    pcge_version TEXT NOT NULL DEFAULT 'PCGE_Modificado_2019',
    is_postable INTEGER NOT NULL DEFAULT 1 CHECK (is_postable IN (0,1)),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1)),
    reviewed_by TEXT,
    reviewed_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_accounts_class ON accounts(account_class, active);

CREATE TABLE IF NOT EXISTS journal_entries (
    id TEXT PRIMARY KEY,
    entry_number INTEGER,
    entry_date TEXT NOT NULL,
    description TEXT NOT NULL,
    reference TEXT,
    currency TEXT NOT NULL DEFAULT 'PEN' CHECK (currency = 'PEN'),
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'reviewed', 'approved', 'posted', 'reversed')),
    source_type TEXT,
    source_id TEXT,
    created_by TEXT NOT NULL,
    reviewed_by TEXT,
    reviewed_at TEXT,
    approved_by TEXT,
    approved_at TEXT,
    posted_by TEXT,
    posted_at TEXT,
    reversal_of TEXT REFERENCES journal_entries(id),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_journal_entries_date_status ON journal_entries(entry_date, status);

CREATE TABLE IF NOT EXISTS journal_lines (
    id TEXT PRIMARY KEY,
    journal_entry_id TEXT NOT NULL REFERENCES journal_entries(id),
    line_number INTEGER NOT NULL,
    account_id TEXT NOT NULL REFERENCES accounts(id),
    description TEXT,
    debit_pen TEXT NOT NULL DEFAULT '0',
    credit_pen TEXT NOT NULL DEFAULT '0',
    original_currency TEXT NOT NULL DEFAULT 'PEN' CHECK (length(original_currency) = 3),
    original_amount TEXT,
    exchange_rate TEXT,
    party_id TEXT REFERENCES parties(id),
    project_id TEXT REFERENCES projects(id),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(journal_entry_id, line_number),
    CHECK (CAST(debit_pen AS NUMERIC) >= 0),
    CHECK (CAST(credit_pen AS NUMERIC) >= 0),
    CHECK ((CAST(debit_pen AS NUMERIC) > 0 AND CAST(credit_pen AS NUMERIC) = 0)
        OR (CAST(credit_pen AS NUMERIC) > 0 AND CAST(debit_pen AS NUMERIC) = 0))
);
CREATE INDEX IF NOT EXISTS idx_journal_lines_account ON journal_lines(account_id, journal_entry_id);


CREATE TABLE IF NOT EXISTS document_imports (
    id TEXT PRIMARY KEY,
    original_filename TEXT NOT NULL,
    extension TEXT NOT NULL CHECK (extension IN ('.xml', '.pdf')),
    mime_type TEXT NOT NULL,
    file_size INTEGER NOT NULL CHECK (file_size > 0),
    sha256 TEXT NOT NULL UNIQUE,
    storage_filename TEXT NOT NULL UNIQUE,
    source_kind TEXT NOT NULL CHECK (source_kind IN ('sunat_xml', 'pdf')),
    import_state TEXT NOT NULL DEFAULT 'received'
        CHECK (import_state IN ('received', 'parsed', 'needs_review', 'approved', 'rejected', 'duplicate', 'failed')),
    parser_name TEXT,
    parser_version TEXT,
    extracted_json TEXT,
    error_message TEXT,
    linked_document_id TEXT REFERENCES documents(id),
    created_by TEXT NOT NULL,
    reviewed_by TEXT,
    reviewed_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_document_imports_state ON document_imports(import_state, created_at);
CREATE INDEX IF NOT EXISTS idx_document_imports_sha ON document_imports(sha256);

"""


def database_path() -> Path:
    """Resolve the configured local database path.
CREATE TABLE IF NOT EXISTS bank_accounts (
    id TEXT PRIMARY KEY,
    bank_name TEXT NOT NULL,
    account_label TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (length(currency) = 3),
    account_last4 TEXT,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(bank_name, account_label, currency)
);

CREATE TABLE IF NOT EXISTS bank_statements (
    id TEXT PRIMARY KEY,
    bank_account_id TEXT NOT NULL REFERENCES bank_accounts(id),
    original_filename TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    storage_filename TEXT NOT NULL UNIQUE,
    statement_date_from TEXT NOT NULL,
    statement_date_to TEXT NOT NULL,
    line_count INTEGER NOT NULL CHECK (line_count > 0),
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(bank_account_id, sha256)
);
CREATE INDEX IF NOT EXISTS idx_bank_statements_account ON bank_statements(bank_account_id, created_at);

CREATE TABLE IF NOT EXISTS bank_statement_lines (
    id TEXT PRIMARY KEY,
    statement_id TEXT NOT NULL REFERENCES bank_statements(id) ON DELETE CASCADE,
    line_number INTEGER NOT NULL,
    transaction_date TEXT NOT NULL,
    description TEXT NOT NULL,
    reference TEXT,
    signed_amount TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (length(currency) = 3),
    reconciliation_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (reconciliation_status IN ('pending', 'reconciled', 'ignored')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(statement_id, line_number),
    CHECK (CAST(signed_amount AS NUMERIC) != 0)
);
CREATE INDEX IF NOT EXISTS idx_bank_statement_lines_match
    ON bank_statement_lines(currency, reconciliation_status, transaction_date);

CREATE TABLE IF NOT EXISTS bank_reconciliation_matches (
    id TEXT PRIMARY KEY,
    statement_line_id TEXT NOT NULL UNIQUE REFERENCES bank_statement_lines(id),
    cash_transaction_id TEXT NOT NULL UNIQUE REFERENCES cash_transactions(id),
    matched_by TEXT NOT NULL,
    match_note TEXT,
    matched_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

"""
    return Path(os.environ.get("BBOS_DB_PATH", "data/boardroom.sqlite3")).expanduser()


def connect(path: str | Path | None = None) -> sqlite3.Connection:
    db_path = Path(path) if path is not None else database_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(db_path), timeout=15, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA busy_timeout = 15000")
    return connection


def initialize(path: str | Path | None = None) -> None:
    with connect(path) as connection:
        connection.executescript(SCHEMA)
        connection.commit()


def connection_dependency(path: str | Path) -> Iterator[sqlite3.Connection]:
    connection = connect(path)
    try:
        yield connection
    finally:
        connection.close()
