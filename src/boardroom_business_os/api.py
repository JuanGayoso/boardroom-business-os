"""Local API for the first BoardRoom Business OS MVP slice."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import sqlite3
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from pypdf import PdfReader
from starlette.responses import FileResponse

from .database import connection_dependency, database_path, initialize
from .xml_import import parse_ubl_document
from .agent_runtime import load_agent_registry, run_weekly_company_review, run_specialist_consultation
from .llm_provider import OpenAICompatibleProvider, ProviderConfigurationError


def _id() -> str:
    return str(uuid4())


def _decimal(value: str, field: str, *, minimum: Decimal | None = None,
             maximum: Decimal | None = None) -> Decimal:
    try:
        result = Decimal(value)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=f"{field} debe ser un decimal válido.") from exc
    if not result.is_finite():
        raise HTTPException(status_code=422, detail=f"{field} debe ser finito.")
    if minimum is not None and result < minimum:
        raise HTTPException(status_code=422, detail=f"{field} está por debajo del mínimo.")
    if maximum is not None and result > maximum:
        raise HTTPException(status_code=422, detail=f"{field} supera el máximo.")
    return result


def _audit(connection: sqlite3.Connection, actor: str, action: str,
           entity_type: str, entity_id: str, detail: dict | None = None) -> None:
    connection.execute(
        """INSERT INTO audit_events(id, actor, action, entity_type, entity_id, detail_json)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (_id(), actor, action, entity_type, entity_id,
         json.dumps(detail or {}, ensure_ascii=False, sort_keys=True)),
    )


class PartyCreate(BaseModel):
    kind: Literal["client", "supplier", "professional", "other"]
    name: str = Field(min_length=2, max_length=200)
    tax_id: str | None = Field(default=None, max_length=30)
    country_code: str = Field(default="PE", min_length=2, max_length=2)
    email: str | None = None
    phone: str | None = None


class OpportunityCreate(BaseModel):
    party_id: str
    name: str = Field(min_length=2, max_length=200)
    service_line: str | None = None
    fee_amount: str
    currency: str = Field(min_length=3, max_length=3)
    probability: str = "0.25"
    expected_close_date: str | None = None
    next_action: str | None = None


class ConvertOpportunity(BaseModel):
    project_name: str = Field(min_length=2, max_length=200)
    signed_amount: str | None = None
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    signed_date: str | None = None
    fee_model: Literal["fixed", "milestone", "time_and_materials", "progress", "mixed"] = "fixed"


class ManualDocumentCreate(BaseModel):
    issuer_tax_id: str = Field(min_length=1, max_length=30)
    receiver_tax_id: str | None = None
    document_type: str = Field(min_length=2, max_length=40)
    series: str = Field(min_length=1, max_length=20)
    number: str = Field(min_length=1, max_length=30)
    issue_date: str | None = None
    due_date: str | None = None
    currency: str = Field(min_length=3, max_length=3)
    exchange_rate: str | None = None
    taxable_base: str | None = None
    igv_amount: str | None = None
    total_amount: str
    project_id: str | None = None


class DocumentImportApproval(BaseModel):
    reviewer: str = Field(min_length=2, max_length=120)
    document: ManualDocumentCreate


class DocumentReview(BaseModel):
    reviewer: str = Field(min_length=2, max_length=120)


class XmlParseRequest(BaseModel):
    xml_text: str = Field(min_length=1)


class TaxRuleCreate(BaseModel):
    rule_type: Literal["igv", "export_service", "detraction_spot",
                       "fourth_category_withholding", "exchange_rate", "other"]
    operation_code: str | None = None
    rate: str | None = None
    threshold: str | None = None
    base_definition: str | None = None
    effective_from: str | None = None
    effective_to: str | None = None
    source_url: str | None = None


class TaxRuleApproval(BaseModel):
    reviewer: str = Field(min_length=2, max_length=120)
    verified_at: str


class FinancialItemCreate(BaseModel):
    direction: Literal["receivable", "payable"]
    party_id: str
    document_id: str | None = None
    project_id: str | None = None
    description: str = Field(min_length=2, max_length=300)
    amount: str
    currency: str = Field(min_length=3, max_length=3)
    due_date: str | None = None


class CashAllocationInput(BaseModel):
    financial_item_id: str
    amount: str


class CashTransactionCreate(BaseModel):
    direction: Literal["receipt", "payment"]
    transaction_date: str
    amount: str
    currency: str = Field(min_length=3, max_length=3)
    reference: str | None = None
    bank_account_label: str | None = None
    allocations: list[CashAllocationInput] = Field(default_factory=list)


class BankAccountCreate(BaseModel):
    bank_name: str = Field(min_length=2, max_length=120)
    account_label: str = Field(min_length=2, max_length=120)
    currency: str = Field(min_length=3, max_length=3)
    account_last4: str | None = Field(default=None, min_length=4, max_length=4)


class BankStatementMatch(BaseModel):
    cash_transaction_id: str
    matched_by: str = Field(min_length=2, max_length=120)
    match_note: str | None = None


class MilestoneCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    due_date: str | None = None
    fee_amount: str | None = None
    currency: str | None = None


class TimeEntryCreate(BaseModel):
    professional_name: str = Field(min_length=2, max_length=120)
    work_date: str
    activity: str | None = None
    hours: str
    cost_rate: str
    currency: str = Field(min_length=3, max_length=3)


class ProjectCostCreate(BaseModel):
    category: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=2, max_length=300)
    vendor_party_id: str | None = None
    amount: str
    currency: str = Field(min_length=3, max_length=3)
    incurred_date: str | None = None
    source_document_id: str | None = None


class DetractionCreate(BaseModel):
    operation_code: str = Field(min_length=1, max_length=80)
    rule_reference: str | None = None
    rate: str
    base_amount: str
    expected_amount: str


class DetractionDeposit(BaseModel):
    deposited_amount: str
    deposit_date: str
    constancia_number: str = Field(min_length=1, max_length=100)
    reviewer: str = Field(min_length=2, max_length=120)


class FeeReceiptDetailsCreate(BaseModel):
    gross_amount: str
    withholding_amount: str
    net_amount: str
    withholding_rule_reference: str | None = None
    reviewer: str = Field(min_length=2, max_length=120)


class ServiceTaxAssessmentCreate(BaseModel):
    classification: Literal["local_taxable", "export_candidate", "exempt",
                             "unaffected", "pending_review"]
    rationale: str = Field(min_length=10)
    evidence_reference: str | None = None


class ServiceTaxAssessmentReview(BaseModel):
    reviewer: str = Field(min_length=2, max_length=120)
    decision: Literal["approved", "rejected"]




class WeeklyReviewRequest(BaseModel):
    question: str = Field(default="Prepara la revisión semanal de la empresa: identifica prioridades, riesgos y decisiones requeridas.", min_length=5, max_length=2000)
    data_cutoff: str | None = None


class MemoryCreate(BaseModel):
    scope: Literal["company", "project"] = "company"
    scope_id: str | None = None
    memory_key: str = Field(min_length=2, max_length=120)
    content: str = Field(min_length=5, max_length=10000)
    source_reference: str | None = None
    confidence: Literal["low", "medium", "high"] = "medium"
    created_by: str = Field(min_length=2, max_length=120)
    expires_at: str | None = None


class HumanReview(BaseModel):
    reviewer: str = Field(min_length=2, max_length=120)
    decision: Literal["approved", "rejected"]


class DecisionCreate(BaseModel):
    title: str = Field(min_length=3, max_length=250)
    question: str = Field(min_length=5, max_length=3000)
    decision_text: str | None = None
    rationale: str | None = None
    owner: str = Field(min_length=2, max_length=120)
    source_run_id: str | None = None
    review_date: str | None = None


class DecisionReview(BaseModel):
    reviewer: str = Field(min_length=2, max_length=120)
    decision: Literal["approved", "rejected", "deferred"]
    decision_text: str | None = None
    rationale: str | None = None


class ActionCreate(BaseModel):
    title: str = Field(min_length=3, max_length=250)
    description: str | None = None
    owner: str = Field(min_length=2, max_length=120)
    due_date: str | None = None
    decision_id: str | None = None
    source_run_id: str | None = None


class ActionStatusUpdate(BaseModel):
    reviewer: str = Field(min_length=2, max_length=120)
    status: Literal["in_progress", "done", "rejected", "cancelled"]




class TaxReviewPackageImport(BaseModel):
    imported_by: str = Field(min_length=2, max_length=120)
    package: dict[str, Any]




class SpecialistConsultRequest(BaseModel):
    question: str = Field(min_length=5, max_length=5000)
    data_cutoff: str | None = None




class ProposalCreate(BaseModel):
    fee_amount: str | None = None
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    proposal_code: str | None = None
    scope_text: str | None = None
    assumptions_text: str | None = None
    exclusions_text: str | None = None


class ProposalStatusUpdate(BaseModel):
    status: Literal["submitted", "rejected", "withdrawn", "superseded"]
    decided_at: str | None = None
    win_loss_reason: str | None = None


class ProposalAcceptConvert(BaseModel):
    project_name: str = Field(min_length=2, max_length=200)
    signed_date: str | None = None
    fee_model: Literal["fixed", "milestone", "time_and_materials", "progress", "mixed"] = "milestone"


class CRMActivityCreate(BaseModel):
    party_id: str | None = None
    opportunity_id: str | None = None
    project_id: str | None = None
    activity_type: Literal["call", "meeting", "email", "site_visit", "proposal", "follow_up", "note", "other"]
    occurred_at: str
    summary: str = Field(min_length=3, max_length=5000)
    owner: str = Field(min_length=2, max_length=120)
    next_action: str | None = None
    next_action_due: str | None = None


class ContractChangeCreate(BaseModel):
    description: str = Field(min_length=5, max_length=3000)
    amount_delta: str
    currency: str = Field(min_length=3, max_length=3)
    requested_date: str | None = None


class ContractChangeReview(BaseModel):
    reviewer: str = Field(min_length=2, max_length=120)
    decision: Literal["approved", "rejected"]


class ContractChangeSign(BaseModel):
    signed_by: str = Field(min_length=2, max_length=120)
    signed_date: str


class MilestoneStatusUpdate(BaseModel):
    status: Literal["in_progress", "accepted", "cancelled"]


class FXRateCreate(BaseModel):
    from_currency: str = Field(min_length=3, max_length=3)
    to_currency: str = Field(min_length=3, max_length=3)
    rate_date: str
    rate: str
    rate_type: Literal["accounting", "tax", "transaction", "closing", "custom"]
    source: str = Field(min_length=3, max_length=500)


class FXRateReview(BaseModel):
    reviewer: str = Field(min_length=2, max_length=120)
    decision: Literal["approved", "rejected"]




class AccountCreate(BaseModel):
    code: str = Field(min_length=2, max_length=20)
    name: str = Field(min_length=2, max_length=200)
    account_class: str = Field(min_length=1, max_length=20)
    parent_code: str | None = None
    description: str | None = None
    pcge_version: str = "PCGE_Modificado_2019"
    is_postable: bool = True


class JournalLineInput(BaseModel):
    account_code: str = Field(min_length=2, max_length=20)
    description: str | None = None
    debit_pen: str = "0"
    credit_pen: str = "0"
    original_currency: str = Field(default="PEN", min_length=3, max_length=3)
    original_amount: str | None = None
    exchange_rate: str | None = None
    party_id: str | None = None
    project_id: str | None = None


class JournalEntryCreate(BaseModel):
    entry_date: str
    description: str = Field(min_length=3, max_length=500)
    reference: str | None = None
    created_by: str = Field(min_length=2, max_length=120)
    source_type: str | None = None
    source_id: str | None = None
    lines: list[JournalLineInput] = Field(min_length=2)


class JournalReview(BaseModel):
    reviewer: str = Field(min_length=2, max_length=120)


class JournalApproval(BaseModel):
    approver: str = Field(min_length=2, max_length=120)


class JournalPost(BaseModel):
    poster: str = Field(min_length=2, max_length=120)


class JournalReversalCreate(BaseModel):
    entry_date: str
    description: str = Field(min_length=3, max_length=500)
    reference: str | None = None
    created_by: str = Field(min_length=2, max_length=120)


def create_app(db_path: str | Path | None = None) -> FastAPI:
    resolved_path = Path(db_path) if db_path is not None else database_path()
    initialize(resolved_path)
    app = FastAPI(
        title="BoardRoom Business OS",
        version="0.1.0",
        description="API local-first para empresas de servicios profesionales. "
                    "Los documentos y reglas requieren revisión humana.",
    )
    app.state.model_provider = None
    app.state.agent_registry = load_agent_registry()
    vault_setting = os.getenv("BBOS_DOCUMENT_VAULT")
    app.state.document_vault = Path(vault_setting).expanduser() if vault_setting else resolved_path.parent / "document-vault"
    app.state.document_vault.mkdir(parents=True, exist_ok=True)

    def db_dependency():
        yield from connection_dependency(resolved_path)

    DB = Depends(db_dependency)

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def dashboard():
        """Serve the Spanish local management cockpit."""
        dashboard_file = Path(__file__).resolve().parent / "static" / "index.html"
        if not dashboard_file.is_file():
            raise HTTPException(status_code=404, detail="Consola web no instalada.")
        return HTMLResponse(dashboard_file.read_text(encoding="utf-8"))

    @app.get("/health")
    def health(connection: sqlite3.Connection = DB):
        connection.execute("SELECT 1")
        return {"status": "ok", "database": "connected", "version": "0.1.0"}

    @app.post("/parties", status_code=201)
    def create_party(payload: PartyCreate, connection: sqlite3.Connection = DB):
        party_id = _id()
        with connection:
            connection.execute(
                """INSERT INTO parties(id, kind, name, tax_id, country_code, email, phone)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (party_id, payload.kind, payload.name, payload.tax_id,
                 payload.country_code.upper(), payload.email, payload.phone),
            )
            _audit(connection, "local-user", "party.created", "party", party_id)
        return dict(connection.execute("SELECT * FROM parties WHERE id = ?", (party_id,)).fetchone())

    @app.get("/parties")
    def list_parties(kind: str | None = None, connection: sqlite3.Connection = DB):
        if kind:
            rows = connection.execute(
                "SELECT * FROM parties WHERE kind = ? AND active = 1 ORDER BY name", (kind,)
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM parties WHERE active = 1 ORDER BY name"
            ).fetchall()
        return [dict(row) for row in rows]

    @app.post("/opportunities", status_code=201)
    def create_opportunity(payload: OpportunityCreate, connection: sqlite3.Connection = DB):
        fee = _decimal(payload.fee_amount, "fee_amount", minimum=Decimal("0"))
        probability = _decimal(payload.probability, "probability",
                               minimum=Decimal("0"), maximum=Decimal("1"))
        if len(payload.currency) != 3:
            raise HTTPException(status_code=422, detail="Usa un código ISO de moneda de tres letras.")
        if not connection.execute("SELECT 1 FROM parties WHERE id = ?", (payload.party_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Cliente no encontrado.")
        opportunity_id = _id()
        with connection:
            connection.execute(
                """INSERT INTO opportunities
                   (id, party_id, name, service_line, fee_amount, currency, probability,
                    expected_close_date, next_action)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (opportunity_id, payload.party_id, payload.name, payload.service_line,
                 str(fee), payload.currency.upper(), str(probability),
                 payload.expected_close_date, payload.next_action),
            )
            _audit(connection, "local-user", "opportunity.created",
                   "opportunity", opportunity_id)
        return dict(connection.execute(
            "SELECT * FROM opportunities WHERE id = ?", (opportunity_id,)
        ).fetchone())

    @app.get("/opportunities")
    def list_opportunities(status: str = "open", connection: sqlite3.Connection = DB):
        rows = connection.execute(
            "SELECT * FROM opportunities WHERE status = ? ORDER BY created_at DESC", (status,)
        ).fetchall()
        return [dict(row) for row in rows]

    @app.get("/reports/pipeline")
    def pipeline(connection: sqlite3.Connection = DB):
        rows = connection.execute(
            "SELECT currency, fee_amount, probability FROM opportunities WHERE status = 'open'"
        ).fetchall()
        totals: dict[str, dict] = {}
        for row in rows:
            currency = row["currency"]
            totals.setdefault(currency, {
                "currency": currency, "opportunity_count": 0,
                "gross_amount": Decimal("0"), "weighted_amount": Decimal("0")
            })
            amount = Decimal(row["fee_amount"])
            probability = Decimal(row["probability"])
            totals[currency]["opportunity_count"] += 1
            totals[currency]["gross_amount"] += amount
            totals[currency]["weighted_amount"] += amount * probability
        return [
            {
                **item,
                "gross_amount": str(item["gross_amount"]),
                "weighted_amount": str(item["weighted_amount"]),
                "basis": "open opportunities only; not contracted revenue or cash",
            }
            for _, item in sorted(totals.items())
        ]

    @app.post("/opportunities/{opportunity_id}/convert", status_code=201)
    def convert_opportunity(opportunity_id: str, payload: ConvertOpportunity,
                            connection: sqlite3.Connection = DB):
        opportunity = connection.execute(
            "SELECT * FROM opportunities WHERE id = ?", (opportunity_id,)
        ).fetchone()
        if not opportunity:
            raise HTTPException(status_code=404, detail="Oportunidad no encontrada.")
        if opportunity["status"] != "open":
            raise HTTPException(status_code=409, detail="Solo se convierten oportunidades abiertas.")
        signed_amount = _decimal(
            payload.signed_amount or opportunity["fee_amount"],
            "signed_amount", minimum=Decimal("0")
        )
        currency = (payload.currency or opportunity["currency"]).upper()
        contract_id, project_id = _id(), _id()
        try:
            with connection:
                connection.execute(
                    """INSERT INTO contracts
                       (id, opportunity_id, party_id, signed_amount, currency, signed_date, fee_model)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (contract_id, opportunity_id, opportunity["party_id"],
                     str(signed_amount), currency, payload.signed_date, payload.fee_model),
                )
                connection.execute(
                    "INSERT INTO projects(id, contract_id, name) VALUES (?, ?, ?)",
                    (project_id, contract_id, payload.project_name),
                )
                connection.execute(
                    "UPDATE opportunities SET status = 'won' WHERE id = ?", (opportunity_id,)
                )
                _audit(connection, "local-user", "opportunity.converted",
                       "opportunity", opportunity_id,
                       {"contract_id": contract_id, "project_id": project_id})
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail="No se pudo convertir la oportunidad.") from exc
        return {"opportunity_id": opportunity_id, "contract_id": contract_id,
                "project_id": project_id, "status": "converted"}

    @app.post("/documents/manual", status_code=201)
    def create_manual_document(payload: ManualDocumentCreate,
                               connection: sqlite3.Connection = DB):
        for field_name in ("total_amount", "taxable_base", "igv_amount", "exchange_rate"):
            field_value = getattr(payload, field_name)
            if field_value is not None:
                _decimal(field_value, field_name, minimum=Decimal("0"))
        document_id = _id()
        try:
            with connection:
                connection.execute(
                    """INSERT INTO documents
                       (id, issuer_tax_id, receiver_tax_id, document_type, series, number,
                        issue_date, due_date, currency, exchange_rate, taxable_base, igv_amount,
                        total_amount, project_id, import_state)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'needs_review')""",
                    (document_id, payload.issuer_tax_id, payload.receiver_tax_id,
                     payload.document_type, payload.series, payload.number, payload.issue_date,
                     payload.due_date, payload.currency.upper(), payload.exchange_rate,
                     payload.taxable_base, payload.igv_amount, payload.total_amount,
                     payload.project_id),
                )
                _audit(connection, "local-user", "document.manual_created",
                       "document", document_id)
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409,
                                detail="Documento duplicado o referencia de proyecto inválida.") from exc
        return dict(connection.execute(
            "SELECT * FROM documents WHERE id = ?", (document_id,)
        ).fetchone())

    @app.get("/documents")
    def list_documents(import_state: str | None = None, connection: sqlite3.Connection = DB):
        if import_state:
            rows = connection.execute(
                "SELECT * FROM documents WHERE import_state = ? ORDER BY created_at DESC",
                (import_state,),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM documents ORDER BY created_at DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    @app.post("/documents/parse-xml")
    def parse_xml(payload: XmlParseRequest):
        try:
            return parse_ubl_document(payload.xml_text)
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"No se pudo interpretar el XML: {exc}") from exc

    @app.post("/documents/{document_id}/approve")
    def approve_document(document_id: str, payload: DocumentReview,
                         connection: sqlite3.Connection = DB):
        document = connection.execute(
            "SELECT * FROM documents WHERE id = ?", (document_id,)
        ).fetchone()
        if not document:
            raise HTTPException(status_code=404, detail="Documento no encontrado.")
        if document["import_state"] not in ("needs_review", "parsed"):
            raise HTTPException(status_code=409, detail="El documento no está pendiente de revisión.")
        with connection:
            connection.execute(
                """UPDATE documents SET import_state = 'approved', reviewed_by = ?,
                   reviewed_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?""",
                (payload.reviewer, document_id),
            )
            _audit(connection, payload.reviewer, "document.approved", "document", document_id)
        return dict(connection.execute(
            "SELECT * FROM documents WHERE id = ?", (document_id,)
        ).fetchone())

    @app.post("/tax/rules", status_code=201)
    def create_tax_rule(payload: TaxRuleCreate, connection: sqlite3.Connection = DB):
        for field_name in ("rate", "threshold"):
            value = getattr(payload, field_name)
            if value is not None:
                _decimal(value, field_name, minimum=Decimal("0"))
        rule_id = _id()
        with connection:
            connection.execute(
                """INSERT INTO tax_rules
                   (id, rule_type, operation_code, rate, threshold, base_definition,
                    effective_from, effective_to, source_url, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'draft')""",
                (rule_id, payload.rule_type, payload.operation_code, payload.rate,
                 payload.threshold, payload.base_definition, payload.effective_from,
                 payload.effective_to, payload.source_url),
            )
            _audit(connection, "local-user", "tax_rule.created", "tax_rule", rule_id)
        return dict(connection.execute(
            "SELECT * FROM tax_rules WHERE id = ?", (rule_id,)
        ).fetchone())

    @app.post("/tax/rules/{rule_id}/approve")
    def approve_tax_rule(rule_id: str, payload: TaxRuleApproval,
                         connection: sqlite3.Connection = DB):
        rule = connection.execute("SELECT * FROM tax_rules WHERE id = ?", (rule_id,)).fetchone()
        if not rule:
            raise HTTPException(status_code=404, detail="Regla tributaria no encontrada.")
        if not rule["source_url"] or not rule["effective_from"]:
            raise HTTPException(status_code=422,
                                detail="La regla requiere fuente oficial y fecha de vigencia.")
        try:
            date.fromisoformat(rule["effective_from"])
            if rule["effective_to"]:
                date.fromisoformat(rule["effective_to"])
            date.fromisoformat(payload.verified_at)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Fecha inválida; usa YYYY-MM-DD.") from exc
        with connection:
            connection.execute(
                """UPDATE tax_rules SET status = 'approved', approved_by = ?, verified_at = ?
                   WHERE id = ?""",
                (payload.reviewer, payload.verified_at, rule_id),
            )
            _audit(connection, payload.reviewer, "tax_rule.approved", "tax_rule", rule_id)
        return dict(connection.execute(
            "SELECT * FROM tax_rules WHERE id = ?", (rule_id,)
        ).fetchone())

    @app.get("/tax/rules/active")
    def active_tax_rules(rule_type: str = Query(min_length=2),
                         on_date: str = Query(default_factory=lambda: date.today().isoformat()),
                         connection: sqlite3.Connection = DB):
        try:
            date.fromisoformat(on_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="on_date debe usar YYYY-MM-DD.") from exc
        rows = connection.execute(
            """SELECT * FROM tax_rules
               WHERE rule_type = ? AND status = 'approved'
               AND effective_from <= ?
               AND (effective_to IS NULL OR effective_to >= ?)
               ORDER BY effective_from DESC""",
            (rule_type, on_date, on_date),
        ).fetchall()
        return [dict(row) for row in rows]

    @app.get("/export/json")
    def export_json(connection: sqlite3.Connection = DB):
        tables = ("parties", "opportunities", "contracts", "projects", "milestones", "documents",
                  "financial_items", "cash_transactions", "payment_allocations", "bank_accounts", "bank_statements", "bank_statement_lines", "bank_reconciliation_matches", "time_entries",
                  "project_costs", "detraction_records", "fee_receipt_details",
                  "service_tax_assessments", "document_imports", "tax_rules", "tax_review_imports", "tax_review_import_items",
                  "agent_runs", "agent_task_runs", "company_memory", "decisions", "action_items", "proposals",
                  "crm_activities", "contract_changes", "billing_events", "exchange_rates", "accounts", "journal_entries", "journal_lines", "audit_events")
        return {
            "format": "bbos-json-export-v1",
            "exported_at": date.today().isoformat(),
            "data": {
                table: [dict(row) for row in connection.execute(f"SELECT * FROM {table}")]
                for table in tables
            },
            "notice": "Interchange export; use the backup procedure for a complete database and document vault backup.",
        }


    @app.post("/financial-items", status_code=201)
    def create_financial_item(payload: FinancialItemCreate,
                              connection: sqlite3.Connection = DB):
        amount = _decimal(payload.amount, "amount", minimum=Decimal("0.01"))
        if not connection.execute("SELECT 1 FROM parties WHERE id = ?", (payload.party_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Tercero no encontrado.")
        if payload.document_id and not connection.execute(
            "SELECT 1 FROM documents WHERE id = ?", (payload.document_id,)
        ).fetchone():
            raise HTTPException(status_code=404, detail="Documento no encontrado.")
        if payload.project_id and not connection.execute(
            "SELECT 1 FROM projects WHERE id = ?", (payload.project_id,)
        ).fetchone():
            raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
        item_id = _id()
        try:
            with connection:
                connection.execute(
                    """INSERT INTO financial_items
                       (id, direction, party_id, document_id, project_id, description,
                        amount, open_balance, currency, due_date)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (item_id, payload.direction, payload.party_id, payload.document_id,
                     payload.project_id, payload.description, str(amount), str(amount),
                     payload.currency.upper(), payload.due_date),
                )
                _audit(connection, "local-user", "financial_item.created",
                       "financial_item", item_id, {"direction": payload.direction})
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409,
                                detail="No se pudo crear la cuenta; puede existir un vínculo duplicado.") from exc
        return dict(connection.execute(
            "SELECT * FROM financial_items WHERE id = ?", (item_id,)
        ).fetchone())

    @app.get("/financial-items")
    def list_financial_items(direction: str | None = None,
                             status: str | None = None,
                             connection: sqlite3.Connection = DB):
        clauses, params = [], []
        if direction:
            clauses.append("direction = ?")
            params.append(direction)
        if status:
            clauses.append("status = ?")
            params.append(status)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = connection.execute(
            "SELECT * FROM financial_items" + where + " ORDER BY due_date, created_at",
            params,
        ).fetchall()
        return [dict(row) for row in rows]

    @app.post("/cash-transactions", status_code=201)
    def create_cash_transaction(payload: CashTransactionCreate,
                                connection: sqlite3.Connection = DB):
        amount = _decimal(payload.amount, "amount", minimum=Decimal("0.01"))
        try:
            date.fromisoformat(payload.transaction_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="transaction_date debe usar YYYY-MM-DD.") from exc
        allocation_total = sum(
            (_decimal(a.amount, "allocation.amount", minimum=Decimal("0.01"))
             for a in payload.allocations), Decimal("0")
        )
        if allocation_total > amount:
            raise HTTPException(status_code=422, detail="Las asignaciones superan el importe del movimiento.")
        expected_item_direction = "receivable" if payload.direction == "receipt" else "payable"
        validated_allocations = []
        for allocation in payload.allocations:
            allocation_amount = _decimal(allocation.amount, "allocation.amount",
                                          minimum=Decimal("0.01"))
            item = connection.execute(
                "SELECT * FROM financial_items WHERE id = ?", (allocation.financial_item_id,)
            ).fetchone()
            if not item:
                raise HTTPException(status_code=404, detail="Cuenta por cobrar/pagar no encontrada.")
            if item["direction"] != expected_item_direction:
                raise HTTPException(status_code=422, detail="El tipo de movimiento no coincide con la cuenta.")
            if item["currency"] != payload.currency.upper():
                raise HTTPException(status_code=422, detail="La moneda del movimiento y de la cuenta debe coincidir.")
            if item["status"] in ("settled", "void") or allocation_amount > Decimal(item["open_balance"]):
                raise HTTPException(status_code=409, detail="La asignación excede el saldo pendiente.")
            validated_allocations.append((item, allocation_amount))

        transaction_id = _id()
        try:
            with connection:
                connection.execute(
                    """INSERT INTO cash_transactions
                       (id, direction, transaction_date, amount, currency, reference, bank_account_label)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (transaction_id, payload.direction, payload.transaction_date, str(amount),
                     payload.currency.upper(), payload.reference, payload.bank_account_label),
                )
                for item, allocation_amount in validated_allocations:
                    new_balance = Decimal(item["open_balance"]) - allocation_amount
                    new_status = "settled" if new_balance == 0 else "partial"
                    connection.execute(
                        "UPDATE financial_items SET open_balance = ?, status = ? WHERE id = ?",
                        (str(new_balance), new_status, item["id"]),
                    )
                    connection.execute(
                        """INSERT INTO payment_allocations(id, transaction_id, financial_item_id, amount)
                           VALUES (?, ?, ?, ?)""",
                        (_id(), transaction_id, item["id"], str(allocation_amount)),
                    )
                    if new_status == "settled":
                        billing_event = connection.execute(
                            "SELECT milestone_id FROM billing_events WHERE financial_item_id = ?",
                            (item["id"],),
                        ).fetchone()
                        if billing_event:
                            connection.execute(
                                "UPDATE billing_events SET status = 'paid' WHERE financial_item_id = ?",
                                (item["id"],),
                            )
                            connection.execute(
                                "UPDATE milestones SET status = 'paid' WHERE id = ?",
                                (billing_event["milestone_id"],),
                            )
                _audit(connection, "local-user", "cash_transaction.created",
                       "cash_transaction", transaction_id,
                       {"allocations": len(validated_allocations)})
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail="No se pudo registrar el movimiento.") from exc
        return {"id": transaction_id, "direction": payload.direction,
                "amount": str(amount), "currency": payload.currency.upper(),
                "allocated_amount": str(allocation_total),
                "unallocated_amount": str(amount - allocation_total)}

    @app.get("/cash-transactions")
    def list_cash_transactions(connection: sqlite3.Connection = DB):
        rows = connection.execute(
            "SELECT * FROM cash_transactions ORDER BY transaction_date DESC, created_at DESC"
        ).fetchall()
        return [dict(row) for row in rows]


    @app.post("/bank-accounts", status_code=201)
    def create_bank_account(payload: BankAccountCreate, connection: sqlite3.Connection = DB):
        account_id = _id()
        try:
            with connection:
                connection.execute(
                    """INSERT INTO bank_accounts
                       (id, bank_name, account_label, currency, account_last4)
                       VALUES (?, ?, ?, ?, ?)""",
                    (account_id, payload.bank_name.strip(), payload.account_label.strip(),
                     payload.currency.upper(), payload.account_last4),
                )
                _audit(connection, "local-user", "bank_account.created", "bank_account",
                       account_id, {"currency": payload.currency.upper()})
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail="La cuenta bancaria ya existe o los datos no son válidos.") from exc
        return dict(connection.execute(
            "SELECT * FROM bank_accounts WHERE id = ?", (account_id,)
        ).fetchone())

    @app.get("/bank-accounts")
    def list_bank_accounts(connection: sqlite3.Connection = DB):
        return [dict(row) for row in connection.execute(
            "SELECT * FROM bank_accounts WHERE active = 1 ORDER BY bank_name, account_label"
        ).fetchall()]

    @app.post("/bank-statements/import-csv", status_code=201)
    async def import_bank_statement_csv(
        bank_account_id: str,
        file: UploadFile = File(...),
        created_by: str = Query(default="local-user", min_length=2, max_length=120),
        connection: sqlite3.Connection = DB,
    ):
        account = connection.execute(
            "SELECT * FROM bank_accounts WHERE id = ? AND active = 1", (bank_account_id,)
        ).fetchone()
        if not account:
            raise HTTPException(status_code=404, detail="Cuenta bancaria no encontrada.")
        raw = await file.read(10 * 1024 * 1024 + 1)
        if not raw:
            raise HTTPException(status_code=422, detail="El archivo CSV está vacío.")
        if len(raw) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="El CSV supera el límite de 10 MB.")
        filename = (file.filename or "bank-statement.csv").replace("\\", "/").split("/")[-1][:180]
        if not filename.lower().endswith(".csv"):
            raise HTTPException(status_code=415, detail="La conciliación requiere un archivo .csv.")
        digest = hashlib.sha256(raw).hexdigest()
        duplicate = connection.execute(
            "SELECT id FROM bank_statements WHERE bank_account_id = ? AND sha256 = ?",
            (bank_account_id, digest),
        ).fetchone()
        if duplicate:
            raise HTTPException(status_code=409, detail={
                "message": "Este estado de cuenta ya fue importado.",
                "statement_id": duplicate["id"],
            })
        try:
            csv_text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise HTTPException(status_code=422, detail="El CSV debe estar codificado en UTF-8.") from exc
        try:
            dialect = csv.Sniffer().sniff(csv_text[:4096], delimiters=",;\t|")
            reader = csv.DictReader(io.StringIO(csv_text), dialect=dialect)
        except csv.Error:
            sample = csv_text.splitlines()[0] if csv_text.splitlines() else ""
            delimiter = ";" if sample.count(";") > sample.count(",") else ","
            reader = csv.DictReader(io.StringIO(csv_text), delimiter=delimiter)
        if not reader.fieldnames:
            raise HTTPException(status_code=422, detail="El CSV no contiene encabezados.")

        def normalize_header(value: str) -> str:
            return "".join(ch.lower() for ch in str(value).strip() if ch.isalnum())

        normalized = {normalize_header(name): name for name in reader.fieldnames if name}
        aliases = {
            "date": ("date", "fecha", "transactiondate", "fechaoperacion", "fechamovimiento"),
            "description": ("description", "descripcion", "glosa", "memo", "detalle", "concepto"),
            "amount": ("amount", "importe", "monto", "transactionamount", "importeoperacion"),
            "currency": ("currency", "moneda", "currencycode"),
            "reference": ("reference", "referencia", "numerooperacion", "operacion", "idoperacion"),
        }
        columns = {key: next((normalized[o] for o in options if o in normalized), None)
                   for key, options in aliases.items()}
        missing = [key for key in ("date", "description", "amount") if not columns[key]]
        if missing:
            raise HTTPException(status_code=422, detail={
                "message": "Faltan columnas obligatorias en el CSV.",
                "required_fields": ["fecha/date", "descripcion/description", "importe/amount"],
                "missing": missing,
            })

        parsed_lines = []
        date_formats = ("%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d")
        for line_no, row in enumerate(reader, start=2):
            if not any(str(value or "").strip() for value in row.values()):
                continue
            try:
                raw_date = str(row.get(columns["date"], "")).strip()
                try:
                    txn_date = date.fromisoformat(raw_date)
                except ValueError:
                    txn_date = None
                    for fmt in date_formats:
                        try:
                            txn_date = datetime.strptime(raw_date, fmt).date()
                            break
                        except ValueError:
                            continue
                    if txn_date is None:
                        raise ValueError("fecha no reconocida")
                raw_amount = str(row.get(columns["amount"], "")).strip().replace(" ", "")
                if "," in raw_amount and "." in raw_amount:
                    if raw_amount.rfind(",") > raw_amount.rfind("."):
                        raw_amount = raw_amount.replace(".", "").replace(",", ".")
                    else:
                        raw_amount = raw_amount.replace(",", "")
                elif "," in raw_amount:
                    raw_amount = raw_amount.replace(",", ".")
                amount = Decimal(raw_amount)
                if not amount.is_finite() or amount == 0:
                    raise ValueError("importe debe ser distinto de cero y finito")
                currency_value = (
                    str(row.get(columns["currency"], account["currency"])).strip().upper()
                    if columns["currency"] else account["currency"]
                )
                if currency_value != account["currency"]:
                    raise ValueError(f"moneda {currency_value} distinta a la cuenta {account['currency']}")
                description = str(row.get(columns["description"], "")).strip() or "Movimiento bancario"
                reference = str(row.get(columns["reference"], "")).strip() if columns["reference"] else ""
                parsed_lines.append({
                    "line_number": line_no, "transaction_date": txn_date.isoformat(),
                    "description": description[:500], "reference": reference[:120] or None,
                    "signed_amount": str(amount), "currency": currency_value,
                })
            except (ValueError, InvalidOperation) as exc:
                raise HTTPException(status_code=422, detail=f"Fila {line_no}: {exc}") from exc
        if not parsed_lines:
            raise HTTPException(status_code=422, detail="El CSV no contiene movimientos válidos.")

        statement_id = _id()
        storage_filename = f"bank-statement-{statement_id}.csv"
        storage_path = app.state.document_vault / storage_filename
        try:
            storage_path.write_bytes(raw)
        except OSError as exc:
            raise HTTPException(status_code=500, detail="No se pudo guardar el CSV original.") from exc
        dates = [date.fromisoformat(item["transaction_date"]) for item in parsed_lines]
        try:
            with connection:
                connection.execute(
                    """INSERT INTO bank_statements
                       (id, bank_account_id, original_filename, sha256, storage_filename,
                        statement_date_from, statement_date_to, line_count, created_by)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (statement_id, bank_account_id, filename, digest, storage_filename,
                     min(dates).isoformat(), max(dates).isoformat(), len(parsed_lines), created_by),
                )
                for line in parsed_lines:
                    connection.execute(
                        """INSERT INTO bank_statement_lines
                           (id, statement_id, line_number, transaction_date, description,
                            reference, signed_amount, currency)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                        (_id(), statement_id, line["line_number"], line["transaction_date"],
                         line["description"], line["reference"], line["signed_amount"], line["currency"]),
                    )
                _audit(connection, created_by, "bank_statement.imported", "bank_statement",
                       statement_id, {"line_count": len(parsed_lines), "sha256": digest})
        except sqlite3.IntegrityError as exc:
            storage_path.unlink(missing_ok=True)
            raise HTTPException(status_code=409, detail="No se pudo registrar el estado de cuenta duplicado.") from exc
        return {
            "id": statement_id, "bank_account_id": bank_account_id,
            "original_filename": filename, "sha256": digest,
            "line_count": len(parsed_lines), "statement_date_from": min(dates).isoformat(),
            "statement_date_to": max(dates).isoformat(),
            "status": "pending_reconciliation",
        }

    @app.get("/bank-statements")
    def list_bank_statements(connection: sqlite3.Connection = DB):
        rows = connection.execute(
            """SELECT s.*, a.bank_name, a.account_label, a.currency AS account_currency
               FROM bank_statements s JOIN bank_accounts a ON a.id = s.bank_account_id
               ORDER BY s.created_at DESC"""
        ).fetchall()
        return [dict(row) for row in rows]

    @app.get("/bank-statements/{statement_id}/reconciliation")
    def get_bank_reconciliation(statement_id: str, connection: sqlite3.Connection = DB):
        statement = connection.execute(
            "SELECT * FROM bank_statements WHERE id = ?", (statement_id,)
        ).fetchone()
        if not statement:
            raise HTTPException(status_code=404, detail="Estado de cuenta no encontrado.")
        counts = connection.execute(
            """SELECT reconciliation_status, COUNT(*) AS count
               FROM bank_statement_lines WHERE statement_id = ?
               GROUP BY reconciliation_status""",
            (statement_id,),
        ).fetchall()
        summary = {row["reconciliation_status"]: row["count"] for row in counts}
        lines = connection.execute(
            """SELECT l.*, m.cash_transaction_id, m.matched_by, m.matched_at, m.match_note
               FROM bank_statement_lines l
               LEFT JOIN bank_reconciliation_matches m ON m.statement_line_id = l.id
               WHERE l.statement_id = ? ORDER BY l.line_number""",
            (statement_id,),
        ).fetchall()
        return {
            "statement": dict(statement),
            "summary": {"total": statement["line_count"], "pending": summary.get("pending", 0),
                        "reconciled": summary.get("reconciled", 0), "ignored": summary.get("ignored", 0)},
            "lines": [dict(row) for row in lines],
        }

    @app.get("/bank-statement-lines/{line_id}/candidates")
    def get_bank_match_candidates(line_id: str, connection: sqlite3.Connection = DB):
        line = connection.execute(
            "SELECT * FROM bank_statement_lines WHERE id = ?", (line_id,)
        ).fetchone()
        if not line:
            raise HTTPException(status_code=404, detail="Movimiento bancario no encontrado.")
        if line["reconciliation_status"] != "pending":
            raise HTTPException(status_code=409, detail="El movimiento ya fue conciliado o ignorado.")
        amount = abs(Decimal(line["signed_amount"]))
        direction = "receipt" if Decimal(line["signed_amount"]) > 0 else "payment"
        rows = connection.execute(
            """SELECT ct.* FROM cash_transactions ct
               LEFT JOIN bank_reconciliation_matches m ON m.cash_transaction_id = ct.id
               WHERE m.id IS NULL AND ct.currency = ? AND ct.direction = ?
                 AND CAST(ct.amount AS NUMERIC) = CAST(? AS NUMERIC)
                 AND date(ct.transaction_date) BETWEEN date(?, '-7 day') AND date(?, '+7 day')
               ORDER BY ABS(julianday(ct.transaction_date) - julianday(?)), ct.created_at DESC
               LIMIT 20""",
            (line["currency"], direction, str(amount), line["transaction_date"],
             line["transaction_date"], line["transaction_date"]),
        ).fetchall()
        return [dict(row) for row in rows]

    @app.post("/bank-statement-lines/{line_id}/match", status_code=201)
    def match_bank_statement_line(line_id: str, payload: BankStatementMatch,
                                  connection: sqlite3.Connection = DB):
        line = connection.execute(
            "SELECT * FROM bank_statement_lines WHERE id = ?", (line_id,)
        ).fetchone()
        if not line:
            raise HTTPException(status_code=404, detail="Movimiento bancario no encontrado.")
        if line["reconciliation_status"] != "pending":
            raise HTTPException(status_code=409, detail="El movimiento bancario ya no está pendiente.")
        cash = connection.execute(
            "SELECT * FROM cash_transactions WHERE id = ?", (payload.cash_transaction_id,)
        ).fetchone()
        if not cash:
            raise HTTPException(status_code=404, detail="Movimiento de caja no encontrado.")
        expected_direction = "receipt" if Decimal(line["signed_amount"]) > 0 else "payment"
        if cash["direction"] != expected_direction:
            raise HTTPException(status_code=422, detail="El signo del movimiento no coincide con cobro/pago.")
        if cash["currency"] != line["currency"]:
            raise HTTPException(status_code=422, detail="La moneda del movimiento no coincide.")
        if Decimal(cash["amount"]) != abs(Decimal(line["signed_amount"])):
            raise HTTPException(status_code=422, detail="El importe no coincide exactamente.")
        bank_date = date.fromisoformat(line["transaction_date"])
        cash_date = date.fromisoformat(cash["transaction_date"])
        if abs((bank_date - cash_date).days) > 7:
            raise HTTPException(status_code=422, detail="La fecha está fuera de la ventana de conciliación de siete días.")
        match_id = _id()
        try:
            with connection:
                connection.execute(
                    """INSERT INTO bank_reconciliation_matches
                       (id, statement_line_id, cash_transaction_id, matched_by, match_note)
                       VALUES (?, ?, ?, ?, ?)""",
                    (match_id, line_id, cash["id"], payload.matched_by, payload.match_note),
                )
                connection.execute(
                    "UPDATE bank_statement_lines SET reconciliation_status = 'reconciled' WHERE id = ?",
                    (line_id,),
                )
                _audit(connection, payload.matched_by, "bank_statement_line.reconciled",
                       "bank_statement_line", line_id,
                       {"cash_transaction_id": cash["id"], "match_id": match_id})
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail="El movimiento de caja o banco ya fue conciliado.") from exc
        return {"id": match_id, "statement_line_id": line_id,
                "cash_transaction_id": cash["id"], "status": "reconciled"}

    @app.post("/projects/{project_id}/milestones", status_code=201)
    def create_milestone(project_id: str, payload: MilestoneCreate,
                         connection: sqlite3.Connection = DB):
        if not connection.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
        if payload.fee_amount is not None:
            _decimal(payload.fee_amount, "fee_amount", minimum=Decimal("0"))
        milestone_id = _id()
        with connection:
            connection.execute(
                """INSERT INTO milestones(id, project_id, name, due_date, fee_amount, currency)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (milestone_id, project_id, payload.name, payload.due_date,
                 payload.fee_amount, payload.currency.upper() if payload.currency else None),
            )
            _audit(connection, "local-user", "milestone.created", "milestone", milestone_id)
        return dict(connection.execute(
            "SELECT * FROM milestones WHERE id = ?", (milestone_id,)
        ).fetchone())

    @app.post("/projects/{project_id}/time-entries", status_code=201)
    def create_time_entry(project_id: str, payload: TimeEntryCreate,
                          connection: sqlite3.Connection = DB):
        if not connection.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
        hours = _decimal(payload.hours, "hours", minimum=Decimal("0.01"))
        cost_rate = _decimal(payload.cost_rate, "cost_rate", minimum=Decimal("0"))
        try:
            date.fromisoformat(payload.work_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="work_date debe usar YYYY-MM-DD.") from exc
        entry_id = _id()
        with connection:
            connection.execute(
                """INSERT INTO time_entries
                   (id, project_id, professional_name, work_date, activity, hours, cost_rate, currency)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (entry_id, project_id, payload.professional_name, payload.work_date,
                 payload.activity, str(hours), str(cost_rate), payload.currency.upper()),
            )
            _audit(connection, "local-user", "time_entry.created", "time_entry", entry_id)
        return {"id": entry_id, "project_id": project_id, "hours": str(hours),
                "cost_rate": str(cost_rate), "estimated_cost": str(hours * cost_rate),
                "approval_status": "pending"}

    @app.post("/time-entries/{entry_id}/approve")
    def approve_time_entry(entry_id: str, payload: DocumentReview,
                           connection: sqlite3.Connection = DB):
        entry = connection.execute("SELECT * FROM time_entries WHERE id = ?", (entry_id,)).fetchone()
        if not entry:
            raise HTTPException(status_code=404, detail="Registro de horas no encontrado.")
        if entry["approval_status"] != "pending":
            raise HTTPException(status_code=409, detail="El registro ya fue revisado.")
        with connection:
            connection.execute(
                "UPDATE time_entries SET approval_status = 'approved' WHERE id = ?", (entry_id,)
            )
            _audit(connection, payload.reviewer, "time_entry.approved", "time_entry", entry_id)
        return {"id": entry_id, "approval_status": "approved", "reviewed_by": payload.reviewer}

    @app.post("/projects/{project_id}/costs", status_code=201)
    def create_project_cost(project_id: str, payload: ProjectCostCreate,
                            connection: sqlite3.Connection = DB):
        if not connection.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
        amount = _decimal(payload.amount, "amount", minimum=Decimal("0"))
        if payload.vendor_party_id and not connection.execute(
            "SELECT 1 FROM parties WHERE id = ?", (payload.vendor_party_id,)
        ).fetchone():
            raise HTTPException(status_code=404, detail="Proveedor no encontrado.")
        cost_id = _id()
        with connection:
            connection.execute(
                """INSERT INTO project_costs
                   (id, project_id, category, description, vendor_party_id,
                    amount, currency, incurred_date, source_document_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (cost_id, project_id, payload.category, payload.description,
                 payload.vendor_party_id, str(amount), payload.currency.upper(),
                 payload.incurred_date, payload.source_document_id),
            )
            _audit(connection, "local-user", "project_cost.created", "project_cost", cost_id)
        return {"id": cost_id, "project_id": project_id, "amount": str(amount),
                "currency": payload.currency.upper(), "approval_status": "pending"}

    @app.post("/project-costs/{cost_id}/approve")
    def approve_project_cost(cost_id: str, payload: DocumentReview,
                             connection: sqlite3.Connection = DB):
        cost = connection.execute("SELECT * FROM project_costs WHERE id = ?", (cost_id,)).fetchone()
        if not cost:
            raise HTTPException(status_code=404, detail="Costo de proyecto no encontrado.")
        if cost["approval_status"] != "pending":
            raise HTTPException(status_code=409, detail="El costo ya fue revisado.")
        with connection:
            connection.execute(
                "UPDATE project_costs SET approval_status = 'approved' WHERE id = ?", (cost_id,)
            )
            _audit(connection, payload.reviewer, "project_cost.approved", "project_cost", cost_id)
        return {"id": cost_id, "approval_status": "approved", "reviewed_by": payload.reviewer}

    @app.get("/reports/cash-forecast")
    def cash_forecast(connection: sqlite3.Connection = DB):
        currencies: dict[str, dict] = {}
        def bucket(currency: str) -> dict:
            return currencies.setdefault(currency, {
                "currency": currency, "open_receivables": Decimal("0"),
                "open_payables": Decimal("0"), "weighted_open_pipeline": Decimal("0"),
                "recorded_receipts": Decimal("0"), "recorded_payments": Decimal("0")
            })
        for row in connection.execute(
            "SELECT direction, currency, open_balance FROM financial_items WHERE status IN ('open','partial')"
        ):
            key = "open_receivables" if row["direction"] == "receivable" else "open_payables"
            bucket(row["currency"])[key] += Decimal(row["open_balance"])
        for row in connection.execute(
            "SELECT currency, fee_amount, probability FROM opportunities WHERE status = 'open'"
        ):
            bucket(row["currency"])["weighted_open_pipeline"] += (
                Decimal(row["fee_amount"]) * Decimal(row["probability"])
            )
        for row in connection.execute("SELECT direction, currency, amount FROM cash_transactions"):
            key = "recorded_receipts" if row["direction"] == "receipt" else "recorded_payments"
            bucket(row["currency"])[key] += Decimal(row["amount"])
        result = []
        for currency, item in sorted(currencies.items()):
            result.append({
                "currency": currency,
                "open_receivables": str(item["open_receivables"]),
                "open_payables": str(item["open_payables"]),
                "net_open_items": str(item["open_receivables"] - item["open_payables"]),
                "weighted_open_pipeline": str(item["weighted_open_pipeline"]),
                "recorded_receipts": str(item["recorded_receipts"]),
                "recorded_payments": str(item["recorded_payments"]),
                "warning": "Pipeline, open items and recorded cash are separate lifecycle views; do not sum them as additive revenue."
            })
        return result

    @app.get("/reports/project-profitability")
    def project_profitability(connection: sqlite3.Connection = DB):
        projects = connection.execute(
            """SELECT p.id, p.name, p.status, c.id AS contract_id, c.signed_amount, c.currency
               FROM projects p JOIN contracts c ON c.id = p.contract_id
               ORDER BY p.name"""
        ).fetchall()
        output = []
        for project in projects:
            project_id = project["id"]
            direct_costs: dict[str, Decimal] = {}
            approved_hours = Decimal("0")
            for row in connection.execute(
                """SELECT hours, cost_rate, currency FROM time_entries
                   WHERE project_id = ? AND approval_status = 'approved'""", (project_id,)
            ):
                approved_hours += Decimal(row["hours"])
                direct_costs[row["currency"]] = direct_costs.get(row["currency"], Decimal("0")) + (
                    Decimal(row["hours"]) * Decimal(row["cost_rate"])
                )
            for row in connection.execute(
                """SELECT amount, currency FROM project_costs
                   WHERE project_id = ? AND approval_status = 'approved'""", (project_id,)
            ):
                direct_costs[row["currency"]] = direct_costs.get(row["currency"], Decimal("0")) + Decimal(row["amount"])
            contract_amount = Decimal(project["signed_amount"])
            signed_changes = connection.execute(
                "SELECT amount_delta FROM contract_changes WHERE contract_id = ? AND status = 'signed'",
                (project["contract_id"],),
            ).fetchall()
            contract_amount += sum((Decimal(row["amount_delta"]) for row in signed_changes), Decimal("0"))
            contract_currency = project["currency"]
            same_currency_cost = direct_costs.get(contract_currency, Decimal("0"))
            output.append({
                "project_id": project_id,
                "project_name": project["name"],
                "status": project["status"],
                "contracted_fee": str(contract_amount),
                "currency": contract_currency,
                "approved_hours": str(approved_hours),
                "approved_direct_costs_by_currency": {k: str(v) for k, v in direct_costs.items()},
                "contract_fee_less_recorded_same_currency_costs": str(contract_amount - same_currency_cost),
                "warning": "Indicador parcial: no representa utilidad contable; excluye ingresos facturados/cobrados, costos pendientes, gastos indirectos e impuestos."
            })
        return output

    @app.post("/documents/{document_id}/detraction", status_code=201)
    def create_detraction_record(document_id: str, payload: DetractionCreate,
                                 connection: sqlite3.Connection = DB):
        if not connection.execute("SELECT 1 FROM documents WHERE id = ?", (document_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Documento no encontrado.")
        rate = _decimal(payload.rate, "rate", minimum=Decimal("0"), maximum=Decimal("1"))
        base = _decimal(payload.base_amount, "base_amount", minimum=Decimal("0"))
        expected = _decimal(payload.expected_amount, "expected_amount", minimum=Decimal("0"))
        record_id = _id()
        try:
            with connection:
                connection.execute(
                    """INSERT INTO detraction_records
                       (id, document_id, operation_code, rule_reference, rate,
                        base_amount, expected_amount)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (record_id, document_id, payload.operation_code, payload.rule_reference,
                     str(rate), str(base), str(expected)),
                )
                _audit(connection, "local-user", "detraction.created", "detraction", record_id)
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail="Ya existe un registro de detracción para este documento.") from exc
        return dict(connection.execute(
            "SELECT * FROM detraction_records WHERE id = ?", (record_id,)
        ).fetchone())

    @app.post("/detractions/{record_id}/deposit")
    def record_detraction_deposit(record_id: str, payload: DetractionDeposit,
                                  connection: sqlite3.Connection = DB):
        record = connection.execute(
            "SELECT * FROM detraction_records WHERE id = ?", (record_id,)
        ).fetchone()
        if not record:
            raise HTTPException(status_code=404, detail="Registro de detracción no encontrado.")
        deposited = _decimal(payload.deposited_amount, "deposited_amount", minimum=Decimal("0.01"))
        try:
            date.fromisoformat(payload.deposit_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="deposit_date debe usar YYYY-MM-DD.") from exc
        status = "deposited" if deposited >= Decimal(record["expected_amount"]) else "pending"
        with connection:
            connection.execute(
                """UPDATE detraction_records SET deposited_amount = ?, deposit_date = ?,
                   constancia_number = ?, reviewed_by = ?, status = ? WHERE id = ?""",
                (str(deposited), payload.deposit_date, payload.constancia_number,
                 payload.reviewer, status, record_id),
            )
            _audit(connection, payload.reviewer, "detraction.deposit_recorded", "detraction", record_id)
        return dict(connection.execute(
            "SELECT * FROM detraction_records WHERE id = ?", (record_id,)
        ).fetchone())

    @app.post("/documents/{document_id}/fee-receipt-details", status_code=201)
    def create_fee_receipt_details(document_id: str, payload: FeeReceiptDetailsCreate,
                                   connection: sqlite3.Connection = DB):
        document = connection.execute(
            "SELECT * FROM documents WHERE id = ?", (document_id,)
        ).fetchone()
        if not document:
            raise HTTPException(status_code=404, detail="Documento no encontrado.")
        if document["document_type"] not in ("receipt_for_fees", "recibo_por_honorarios", "RH"):
            raise HTTPException(status_code=422, detail="El documento no está clasificado como recibo por honorarios.")
        gross = _decimal(payload.gross_amount, "gross_amount", minimum=Decimal("0"))
        withheld = _decimal(payload.withholding_amount, "withholding_amount", minimum=Decimal("0"))
        net = _decimal(payload.net_amount, "net_amount", minimum=Decimal("0"))
        if gross != withheld + net:
            raise HTTPException(status_code=422, detail="Bruto debe ser igual a retención más neto.")
        detail_id = _id()
        try:
            with connection:
                connection.execute(
                    """INSERT INTO fee_receipt_details
                       (id, document_id, gross_amount, withholding_amount, net_amount,
                        withholding_rule_reference, reviewed_by)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (detail_id, document_id, str(gross), str(withheld), str(net),
                     payload.withholding_rule_reference, payload.reviewer),
                )
                _audit(connection, payload.reviewer, "fee_receipt.reviewed",
                       "fee_receipt_detail", detail_id)
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail="El recibo ya tiene detalle de retención.") from exc
        return dict(connection.execute(
            "SELECT * FROM fee_receipt_details WHERE id = ?", (detail_id,)
        ).fetchone())

    @app.post("/documents/{document_id}/service-tax-assessment", status_code=201)
    def create_service_tax_assessment(document_id: str,
                                      payload: ServiceTaxAssessmentCreate,
                                      connection: sqlite3.Connection = DB):
        if not connection.execute("SELECT 1 FROM documents WHERE id = ?", (document_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Documento no encontrado.")
        assessment_id = _id()
        try:
            with connection:
                connection.execute(
                    """INSERT INTO service_tax_assessments
                       (id, document_id, classification, rationale, evidence_reference)
                       VALUES (?, ?, ?, ?, ?)""",
                    (assessment_id, document_id, payload.classification,
                     payload.rationale, payload.evidence_reference),
                )
                _audit(connection, "local-user", "service_tax_assessment.created",
                       "service_tax_assessment", assessment_id)
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail="El documento ya tiene una evaluación tributaria.") from exc
        return dict(connection.execute(
            "SELECT * FROM service_tax_assessments WHERE id = ?", (assessment_id,)
        ).fetchone())

    @app.post("/service-tax-assessments/{assessment_id}/review")
    def review_service_tax_assessment(assessment_id: str,
                                     payload: ServiceTaxAssessmentReview,
                                     connection: sqlite3.Connection = DB):
        assessment = connection.execute(
            "SELECT * FROM service_tax_assessments WHERE id = ?", (assessment_id,)
        ).fetchone()
        if not assessment:
            raise HTTPException(status_code=404, detail="Evaluación tributaria no encontrada.")
        if assessment["status"] != "needs_review":
            raise HTTPException(status_code=409, detail="La evaluación ya fue revisada.")
        with connection:
            connection.execute(
                """UPDATE service_tax_assessments SET status = ?, reviewed_by = ?,
                   reviewed_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?""",
                (payload.decision, payload.reviewer, assessment_id),
            )
            _audit(connection, payload.reviewer, "service_tax_assessment.reviewed",
                   "service_tax_assessment", assessment_id, {"decision": payload.decision})
        return dict(connection.execute(
            "SELECT * FROM service_tax_assessments WHERE id = ?", (assessment_id,)
        ).fetchone())


    @app.get("/agents")
    def list_agents():
        return app.state.agent_registry.get("agents", [])

    @app.get("/agent-workflows")
    def list_agent_workflows():
        workflow_path = Path(__file__).resolve().parents[2] / "config" / "workflows" / "weekly-company-review.json"
        if workflow_path.exists():
            return [json.loads(workflow_path.read_text(encoding="utf-8"))]
        return [{"workflow_key": "weekly_company_review", "status": "configured"}]

    @app.post("/agent-workflows/weekly-company-review", status_code=201)
    async def start_weekly_company_review(payload: WeeklyReviewRequest,
                                          connection: sqlite3.Connection = DB):
        provider = app.state.model_provider
        if provider is None:
            try:
                provider = OpenAICompatibleProvider.from_environment()
            except ProviderConfigurationError as exc:
                raise HTTPException(status_code=503, detail=str(exc)) from exc
        if payload.data_cutoff:
            try:
                date.fromisoformat(payload.data_cutoff)
            except ValueError as exc:
                raise HTTPException(status_code=422, detail="data_cutoff debe usar YYYY-MM-DD.") from exc
        return await run_weekly_company_review(connection, provider,
                                                question=payload.question,
                                                data_cutoff=payload.data_cutoff)


    @app.post("/agents/{agent_id}/consult", status_code=201)
    async def consult_specialist(agent_id: str, payload: SpecialistConsultRequest,
                                 connection: sqlite3.Connection = DB):
        agent = next(
            (item for item in app.state.agent_registry.get("agents", [])
             if item.get("id") == agent_id),
            None,
        )
        if agent is None:
            raise HTTPException(status_code=404, detail="Agente no encontrado en el registro.")
        if agent.get("type") != "specialist":
            raise HTTPException(status_code=400, detail="Esta ruta solo admite agentes especialistas.")
        if payload.data_cutoff:
            try:
                date.fromisoformat(payload.data_cutoff)
            except ValueError as exc:
                raise HTTPException(status_code=422, detail="data_cutoff debe usar YYYY-MM-DD.") from exc
        provider = app.state.model_provider
        if provider is None:
            try:
                provider = OpenAICompatibleProvider.from_environment()
            except ProviderConfigurationError as exc:
                raise HTTPException(status_code=503, detail=str(exc)) from exc
        return await run_specialist_consultation(
            connection, provider, agent, question=payload.question, data_cutoff=payload.data_cutoff
        )


    @app.get("/agent-runs")
    def list_agent_runs(limit: int = Query(default=20, ge=1, le=100),
                        connection: sqlite3.Connection = DB):
        rows = connection.execute(
            "SELECT id, workflow_key, status, question, data_cutoff, provider_name, model_name, started_at, completed_at FROM agent_runs ORDER BY started_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]

    @app.get("/agent-runs/{run_id}")
    def get_agent_run(run_id: str, connection: sqlite3.Connection = DB):
        run = connection.execute("SELECT * FROM agent_runs WHERE id = ?", (run_id,)).fetchone()
        if not run:
            raise HTTPException(status_code=404, detail="Ejecución de agentes no encontrada.")
        result = dict(run)
        result["result"] = json.loads(result["result_json"]) if result["result_json"] else None
        result["tasks"] = [dict(row) for row in connection.execute(
            "SELECT id, agent_id, status, input_json, output_text, error, started_at, finished_at FROM agent_task_runs WHERE run_id = ? ORDER BY agent_id",
            (run_id,),
        ).fetchall()]
        for task in result["tasks"]:
            task["input"] = json.loads(task.pop("input_json"))
        return result

    @app.post("/company-memory", status_code=201)
    def create_company_memory(payload: MemoryCreate, connection: sqlite3.Connection = DB):
        if payload.scope == "company" and payload.scope_id is not None:
            raise HTTPException(status_code=422, detail="La memoria de empresa no debe incluir scope_id.")
        if payload.scope == "project":
            if not payload.scope_id:
                raise HTTPException(status_code=422, detail="La memoria de proyecto requiere scope_id.")
            if not connection.execute("SELECT 1 FROM projects WHERE id = ?", (payload.scope_id,)).fetchone():
                raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
        if payload.expires_at:
            try:
                date.fromisoformat(payload.expires_at)
            except ValueError as exc:
                raise HTTPException(status_code=422, detail="expires_at debe usar YYYY-MM-DD.") from exc
        memory_id = _id()
        with connection:
            connection.execute(
                """INSERT INTO company_memory
                   (id, scope, scope_id, memory_key, content, source_reference, confidence, created_by, expires_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (memory_id, payload.scope, payload.scope_id, payload.memory_key, payload.content,
                 payload.source_reference, payload.confidence, payload.created_by, payload.expires_at),
            )
            _audit(connection, payload.created_by, "memory.created", "company_memory", memory_id,
                   {"scope": payload.scope, "status": "pending"})
        return dict(connection.execute("SELECT * FROM company_memory WHERE id = ?", (memory_id,)).fetchone())

    @app.get("/company-memory")
    def list_company_memory(scope: str | None = None, scope_id: str | None = None,
                            status: str = "approved",
                            connection: sqlite3.Connection = DB):
        if status not in ("approved", "pending", "rejected", "expired"):
            raise HTTPException(status_code=422, detail="Estado de memoria inválido.")
        clauses, params = ["status = ?"], [status]
        if scope:
            clauses.append("scope = ?")
            params.append(scope)
        if scope_id:
            clauses.append("scope_id = ?")
            params.append(scope_id)
        rows = connection.execute(
            "SELECT * FROM company_memory WHERE " + " AND ".join(clauses) + " ORDER BY created_at DESC",
            params,
        ).fetchall()
        return [dict(row) for row in rows]

    @app.post("/company-memory/{memory_id}/review")
    def review_company_memory(memory_id: str, payload: HumanReview,
                              connection: sqlite3.Connection = DB):
        memory = connection.execute("SELECT * FROM company_memory WHERE id = ?", (memory_id,)).fetchone()
        if not memory:
            raise HTTPException(status_code=404, detail="Memoria no encontrada.")
        if memory["status"] != "pending":
            raise HTTPException(status_code=409, detail="La memoria ya fue revisada.")
        with connection:
            connection.execute("UPDATE company_memory SET status = ?, approved_by = ? WHERE id = ?",
                                (payload.decision, payload.reviewer, memory_id))
            _audit(connection, payload.reviewer, "memory.reviewed", "company_memory", memory_id,
                   {"decision": payload.decision})
        return dict(connection.execute("SELECT * FROM company_memory WHERE id = ?", (memory_id,)).fetchone())

    @app.post("/decisions", status_code=201)
    def create_decision(payload: DecisionCreate, connection: sqlite3.Connection = DB):
        if payload.source_run_id and not connection.execute(
            "SELECT 1 FROM agent_runs WHERE id = ?", (payload.source_run_id,)
        ).fetchone():
            raise HTTPException(status_code=404, detail="Ejecución de agentes no encontrada.")
        decision_id = _id()
        with connection:
            connection.execute(
                """INSERT INTO decisions
                   (id, title, question, decision_text, rationale, owner, source_run_id, review_date)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (decision_id, payload.title, payload.question, payload.decision_text, payload.rationale,
                 payload.owner, payload.source_run_id, payload.review_date),
            )
            _audit(connection, payload.owner, "decision.created", "decision", decision_id)
        return dict(connection.execute("SELECT * FROM decisions WHERE id = ?", (decision_id,)).fetchone())

    @app.get("/decisions")
    def list_decisions(status: str | None = None, connection: sqlite3.Connection = DB):
        if status:
            rows = connection.execute("SELECT * FROM decisions WHERE status = ? ORDER BY created_at DESC",
                                      (status,)).fetchall()
        else:
            rows = connection.execute("SELECT * FROM decisions ORDER BY created_at DESC").fetchall()
        return [dict(row) for row in rows]

    @app.post("/decisions/{decision_id}/review")
    def review_decision(decision_id: str, payload: DecisionReview,
                        connection: sqlite3.Connection = DB):
        decision = connection.execute("SELECT * FROM decisions WHERE id = ?", (decision_id,)).fetchone()
        if not decision:
            raise HTTPException(status_code=404, detail="Decisión no encontrada.")
        if decision["status"] != "proposed":
            raise HTTPException(status_code=409, detail="La decisión ya fue revisada.")
        with connection:
            connection.execute(
                """UPDATE decisions SET status = ?, decision_text = COALESCE(?, decision_text),
                   rationale = COALESCE(?, rationale), reviewed_by = ?,
                   reviewed_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?""",
                (payload.decision, payload.decision_text, payload.rationale, payload.reviewer, decision_id),
            )
            _audit(connection, payload.reviewer, "decision.reviewed", "decision", decision_id,
                   {"decision": payload.decision})
        return dict(connection.execute("SELECT * FROM decisions WHERE id = ?", (decision_id,)).fetchone())

    @app.post("/action-items", status_code=201)
    def create_action_item(payload: ActionCreate, connection: sqlite3.Connection = DB):
        if payload.decision_id and not connection.execute(
            "SELECT 1 FROM decisions WHERE id = ?", (payload.decision_id,)
        ).fetchone():
            raise HTTPException(status_code=404, detail="Decisión no encontrada.")
        if payload.source_run_id and not connection.execute(
            "SELECT 1 FROM agent_runs WHERE id = ?", (payload.source_run_id,)
        ).fetchone():
            raise HTTPException(status_code=404, detail="Ejecución de agentes no encontrada.")
        if payload.due_date:
            try:
                date.fromisoformat(payload.due_date)
            except ValueError as exc:
                raise HTTPException(status_code=422, detail="due_date debe usar YYYY-MM-DD.") from exc
        action_id = _id()
        with connection:
            connection.execute(
                """INSERT INTO action_items
                   (id, title, description, owner, due_date, decision_id, source_run_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (action_id, payload.title, payload.description, payload.owner, payload.due_date,
                 payload.decision_id, payload.source_run_id),
            )
            _audit(connection, payload.owner, "action.created", "action_item", action_id,
                   {"status": "proposed"})
        return dict(connection.execute("SELECT * FROM action_items WHERE id = ?", (action_id,)).fetchone())

    @app.get("/action-items")
    def list_action_items(status: str | None = None, connection: sqlite3.Connection = DB):
        if status:
            rows = connection.execute("SELECT * FROM action_items WHERE status = ? ORDER BY due_date, created_at",
                                      (status,)).fetchall()
        else:
            rows = connection.execute("SELECT * FROM action_items ORDER BY due_date, created_at").fetchall()
        return [dict(row) for row in rows]

    @app.post("/action-items/{action_id}/approve")
    def approve_action_item(action_id: str, payload: DocumentReview,
                            connection: sqlite3.Connection = DB):
        action = connection.execute("SELECT * FROM action_items WHERE id = ?", (action_id,)).fetchone()
        if not action:
            raise HTTPException(status_code=404, detail="Acción no encontrada.")
        if action["status"] != "proposed":
            raise HTTPException(status_code=409, detail="La acción ya fue revisada.")
        with connection:
            connection.execute(
                """UPDATE action_items SET status = 'approved', approved_by = ?,
                   approved_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?""",
                (payload.reviewer, action_id),
            )
            _audit(connection, payload.reviewer, "action.approved", "action_item", action_id)
        return dict(connection.execute("SELECT * FROM action_items WHERE id = ?", (action_id,)).fetchone())

    @app.post("/action-items/{action_id}/status")
    def update_action_status(action_id: str, payload: ActionStatusUpdate,
                             connection: sqlite3.Connection = DB):
        action = connection.execute("SELECT * FROM action_items WHERE id = ?", (action_id,)).fetchone()
        if not action:
            raise HTTPException(status_code=404, detail="Acción no encontrada.")
        allowed = {"approved": {"in_progress", "done", "cancelled"},
                   "in_progress": {"done", "cancelled"}}
        if payload.status not in allowed.get(action["status"], set()):
            raise HTTPException(status_code=409, detail="Transición de estado no permitida.")
        with connection:
            connection.execute(
                "UPDATE action_items SET status = ?, completed_at = CASE WHEN ? = 'done' THEN strftime('%Y-%m-%dT%H:%M:%fZ','now') ELSE completed_at END WHERE id = ?",
                (payload.status, payload.status, action_id),
            )
            _audit(connection, payload.reviewer, "action.status_changed", "action_item", action_id,
                   {"from": action["status"], "to": payload.status})
        return dict(connection.execute("SELECT * FROM action_items WHERE id = ?", (action_id,)).fetchone())



    @app.post("/tax-review/import", status_code=201)
    def import_accountant_tax_review(payload: TaxReviewPackageImport,
                                     connection: sqlite3.Connection = DB):
        package = payload.package
        required_package_fields = ("package_id", "schema_version", "jurisdiction", "tax_year", "rules")
        missing = [field for field in required_package_fields if field not in package]
        if missing:
            raise HTTPException(status_code=422, detail=f"Faltan campos: {', '.join(missing)}")
        if package["jurisdiction"] != "PE":
            raise HTTPException(status_code=422, detail="Este importador solo acepta paquetes de Perú.")
        if not str(package["package_id"]).startswith("BBOS-PE-TAX-"):
            raise HTTPException(status_code=422, detail="package_id no corresponde a un paquete tributario BBOS de Perú.")
        if str(package["schema_version"]) != "1.0.0":
            raise HTTPException(status_code=422, detail="Versión de paquete no soportada.")
        try:
            tax_year = int(package["tax_year"])
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail="tax_year debe ser un año numérico.") from exc
        if tax_year < 2000 or tax_year > 2100:
            raise HTTPException(status_code=422, detail="tax_year fuera del rango permitido.")
        if not isinstance(package["rules"], list) or not package["rules"]:
            raise HTTPException(status_code=422, detail="rules debe ser una lista no vacía.")
        parameter_ids = []
        reviewed = []
        pending_count = 0
        allowed_decisions = {"approved", "approved_with_changes", "rejected", "needs_more_information"}
        for index, item in enumerate(package["rules"]):
            if not isinstance(item, dict) or not item.get("parameter_id"):
                raise HTTPException(status_code=422, detail=f"Regla {index + 1}: falta parameter_id.")
            parameter_id = item["parameter_id"]
            parameter_ids.append(parameter_id)
            review = item.get("accountant_review") or {}
            decision = review.get("decision", "pending")
            if decision in ("pending", None, ""):
                pending_count += 1
                continue
            if decision not in allowed_decisions:
                raise HTTPException(status_code=422, detail=f"{parameter_id}: decisión de contador inválida.")
            source = item.get("source") or {}
            if not source.get("url") and not review.get("replacement_source_url"):
                raise HTTPException(status_code=422, detail=f"{parameter_id}: falta URL de fuente para revisar el parámetro.")
            if decision in ("rejected", "needs_more_information") and not str(review.get("comments") or "").strip():
                raise HTTPException(status_code=422, detail=f"{parameter_id}: agrega un comentario para rechazo o información pendiente.")
            reviewer = str(review.get("reviewer") or "").strip()
            review_date = str(review.get("review_date") or "").strip()
            if len(reviewer) < 2:
                raise HTTPException(status_code=422, detail=f"{parameter_id}: falta el nombre del contador.")
            try:
                date.fromisoformat(review_date)
            except ValueError as exc:
                raise HTTPException(status_code=422, detail=f"{parameter_id}: review_date debe usar YYYY-MM-DD.") from exc
            corrected_value = review.get("corrected_value")
            corrected_applicability = str(review.get("corrected_applicability") or "")
            if decision == "approved_with_changes" and corrected_value is None and not corrected_applicability.strip():
                raise HTTPException(status_code=422, detail=f"{parameter_id}: approved_with_changes requiere valor o condición corregida.")
            if "proposed_value" not in item:
                raise HTTPException(status_code=422, detail=f"{parameter_id}: falta proposed_value original.")
            reviewed.append({
                "parameter_id": parameter_id,
                "decision": decision,
                "proposed_value": item["proposed_value"],
                "corrected_value": corrected_value,
                "corrected_applicability": corrected_applicability,
                "comments": str(review.get("comments") or ""),
                "reviewer": reviewer,
                "review_date": review_date,
                "replacement_source_url": str(review.get("replacement_source_url") or ""),
                "item_json": item,
            })
        if len(set(parameter_ids)) != len(parameter_ids):
            raise HTTPException(status_code=422, detail="El paquete contiene parameter_id duplicados.")
        if not reviewed:
            raise HTTPException(status_code=422, detail="No hay reglas con revisión efectiva del contador para importar.")
        has_attention = any(x["decision"] in ("rejected", "needs_more_information") for x in reviewed)
        status = "requires_attention" if has_attention else (
            "accountant_review_recorded" if pending_count == 0 else "partial_review"
        )
        import_id = _id()
        with connection:
            connection.execute(
                """INSERT INTO tax_review_imports
                   (id, package_id, schema_version, tax_year, imported_by, status,
                    package_json, reviewed_items, pending_items)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (import_id, str(package["package_id"]), str(package["schema_version"]),
                 tax_year, payload.imported_by, status,
                 json.dumps(package, ensure_ascii=False, sort_keys=True),
                 len(reviewed), pending_count),
            )
            for item in reviewed:
                connection.execute(
                    """INSERT INTO tax_review_import_items
                       (id, import_id, parameter_id, decision, proposed_value_json,
                        corrected_value_json, corrected_applicability, comments, reviewer,
                        review_date, replacement_source_url, item_json)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (_id(), import_id, item["parameter_id"], item["decision"],
                     json.dumps(item["proposed_value"], ensure_ascii=False),
                     json.dumps(item["corrected_value"], ensure_ascii=False) if item["corrected_value"] is not None else None,
                     item["corrected_applicability"], item["comments"], item["reviewer"],
                     item["review_date"], item["replacement_source_url"],
                     json.dumps(item["item_json"], ensure_ascii=False, sort_keys=True)),
                )
            _audit(connection, payload.imported_by, "tax_review_package.imported",
                   "tax_review_import", import_id,
                   {"package_id": package["package_id"], "reviewed_items": len(reviewed),
                    "pending_items": pending_count, "status": status,
                    "tax_rules_activated": False})
        return {
            "import_id": import_id,
            "package_id": package["package_id"],
            "status": status,
            "reviewed_items": len(reviewed),
            "pending_items": pending_count,
            "rules_activated": False,
            "message": "Comentarios y aprobación del contador registrados. La importación no activa ninguna regla tributaria."
        }

    @app.get("/tax-review/imports")
    def list_tax_review_imports(limit: int = Query(default=20, ge=1, le=100),
                                connection: sqlite3.Connection = DB):
        rows = connection.execute(
            """SELECT id, package_id, schema_version, tax_year, imported_by, status,
               reviewed_items, pending_items, created_at
               FROM tax_review_imports ORDER BY created_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]

    @app.get("/tax-review/imports/{import_id}")
    def get_tax_review_import(import_id: str, connection: sqlite3.Connection = DB):
        imported = connection.execute(
            "SELECT * FROM tax_review_imports WHERE id = ?", (import_id,)
        ).fetchone()
        if not imported:
            raise HTTPException(status_code=404, detail="Importación del contador no encontrada.")
        result = dict(imported)
        result["package"] = json.loads(result.pop("package_json"))
        items = connection.execute(
            "SELECT * FROM tax_review_import_items WHERE import_id = ? ORDER BY parameter_id",
            (import_id,),
        ).fetchall()
        result["items"] = []
        for row in items:
            item = dict(row)
            item["proposed_value"] = json.loads(item.pop("proposed_value_json"))
            item["corrected_value"] = json.loads(item.pop("corrected_value_json")) if item["corrected_value_json"] else None
            item["original_reviewed_item"] = json.loads(item.pop("item_json"))
            result["items"].append(item)
        result["rules_activated"] = False
        return result



    @app.post("/opportunities/{opportunity_id}/proposals", status_code=201)
    def create_proposal(opportunity_id: str, payload: ProposalCreate,
                        connection: sqlite3.Connection = DB):
        opportunity = connection.execute(
            "SELECT * FROM opportunities WHERE id = ?", (opportunity_id,)
        ).fetchone()
        if not opportunity:
            raise HTTPException(status_code=404, detail="Oportunidad no encontrada.")
        if opportunity["status"] != "open":
            raise HTTPException(status_code=409, detail="Solo se crean propuestas para oportunidades abiertas.")
        amount = _decimal(payload.fee_amount or opportunity["fee_amount"], "fee_amount", minimum=Decimal("0"))
        currency = (payload.currency or opportunity["currency"]).upper()
        version = connection.execute(
            "SELECT COALESCE(MAX(version), 0) + 1 AS next_version FROM proposals WHERE opportunity_id = ?",
            (opportunity_id,),
        ).fetchone()["next_version"]
        proposal_id = _id()
        with connection:
            connection.execute(
                """INSERT INTO proposals
                   (id, opportunity_id, version, proposal_code, fee_amount, currency,
                    scope_text, assumptions_text, exclusions_text)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (proposal_id, opportunity_id, version, payload.proposal_code, str(amount), currency,
                 payload.scope_text, payload.assumptions_text, payload.exclusions_text),
            )
            _audit(connection, "local-user", "proposal.created", "proposal", proposal_id,
                   {"version": version, "opportunity_id": opportunity_id})
        return dict(connection.execute("SELECT * FROM proposals WHERE id = ?", (proposal_id,)).fetchone())

    @app.get("/proposals")
    def list_proposals(opportunity_id: str | None = None, status: str | None = None,
                       connection: sqlite3.Connection = DB):
        clauses, params = [], []
        if opportunity_id:
            clauses.append("opportunity_id = ?")
            params.append(opportunity_id)
        if status:
            clauses.append("status = ?")
            params.append(status)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = connection.execute(
            "SELECT * FROM proposals" + where + " ORDER BY opportunity_id, version DESC", params
        ).fetchall()
        return [dict(row) for row in rows]

    @app.post("/proposals/{proposal_id}/status")
    def update_proposal_status(proposal_id: str, payload: ProposalStatusUpdate,
                               connection: sqlite3.Connection = DB):
        proposal = connection.execute("SELECT * FROM proposals WHERE id = ?", (proposal_id,)).fetchone()
        if not proposal:
            raise HTTPException(status_code=404, detail="Propuesta no encontrada.")
        allowed = {
            "draft": {"submitted", "withdrawn"},
            "submitted": {"rejected", "withdrawn", "superseded"},
        }
        if payload.status not in allowed.get(proposal["status"], set()):
            raise HTTPException(status_code=409, detail="Transición de propuesta no permitida.")
        decided_at = payload.decided_at
        if decided_at:
            try:
                date.fromisoformat(decided_at)
            except ValueError as exc:
                raise HTTPException(status_code=422, detail="decided_at debe usar YYYY-MM-DD.") from exc
        if payload.status == "submitted":
            decided_at = None
        with connection:
            connection.execute(
                """UPDATE proposals SET status = ?,
                   submitted_at = CASE WHEN ? = 'submitted' THEN strftime('%Y-%m-%dT%H:%M:%fZ','now') ELSE submitted_at END,
                   decided_at = ?, win_loss_reason = ? WHERE id = ?""",
                (payload.status, payload.status, decided_at, payload.win_loss_reason, proposal_id),
            )
            _audit(connection, "local-user", "proposal.status_changed", "proposal", proposal_id,
                   {"status": payload.status})
        return dict(connection.execute("SELECT * FROM proposals WHERE id = ?", (proposal_id,)).fetchone())

    @app.post("/proposals/{proposal_id}/accept-and-convert", status_code=201)
    def accept_proposal_and_convert(proposal_id: str, payload: ProposalAcceptConvert,
                                    connection: sqlite3.Connection = DB):
        proposal = connection.execute("SELECT * FROM proposals WHERE id = ?", (proposal_id,)).fetchone()
        if not proposal:
            raise HTTPException(status_code=404, detail="Propuesta no encontrada.")
        if proposal["status"] != "submitted":
            raise HTTPException(status_code=409, detail="Solo se puede adjudicar una propuesta enviada.")
        opportunity = connection.execute(
            "SELECT * FROM opportunities WHERE id = ?", (proposal["opportunity_id"],)
        ).fetchone()
        if not opportunity or opportunity["status"] != "open":
            raise HTTPException(status_code=409, detail="La oportunidad ya no está abierta.")
        if payload.signed_date:
            try:
                date.fromisoformat(payload.signed_date)
            except ValueError as exc:
                raise HTTPException(status_code=422, detail="signed_date debe usar YYYY-MM-DD.") from exc
        contract_id, project_id = _id(), _id()
        try:
            with connection:
                connection.execute(
                    """INSERT INTO contracts
                       (id, opportunity_id, party_id, signed_amount, currency, signed_date, fee_model)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (contract_id, opportunity["id"], opportunity["party_id"],
                     proposal["fee_amount"], proposal["currency"], payload.signed_date, payload.fee_model),
                )
                connection.execute(
                    "INSERT INTO projects(id, contract_id, name) VALUES (?, ?, ?)",
                    (project_id, contract_id, payload.project_name),
                )
                connection.execute(
                    "UPDATE opportunities SET status = 'won' WHERE id = ?", (opportunity["id"],)
                )
                connection.execute(
                    """UPDATE proposals SET status = 'superseded'
                       WHERE opportunity_id = ? AND id <> ? AND status IN ('draft','submitted')""",
                    (opportunity["id"], proposal_id),
                )
                connection.execute(
                    """UPDATE proposals SET status = 'accepted',
                       decided_at = strftime('%Y-%m-%dT%H:%M:%fZ','now')
                       WHERE id = ?""",
                    (proposal_id,),
                )
                _audit(connection, "local-user", "proposal.awarded_and_converted",
                       "proposal", proposal_id,
                       {"contract_id": contract_id, "project_id": project_id})
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail="No se pudo convertir la propuesta.") from exc
        return {"proposal_id": proposal_id, "opportunity_id": opportunity["id"],
                "contract_id": contract_id, "project_id": project_id, "status": "converted"}

    @app.post("/crm/activities", status_code=201)
    def create_crm_activity(payload: CRMActivityCreate,
                             connection: sqlite3.Connection = DB):
        if not any((payload.party_id, payload.opportunity_id, payload.project_id)):
            raise HTTPException(status_code=422, detail="Vincula la actividad a un cliente, oportunidad o proyecto.")
        for field_name, table, value in (
            ("party_id", "parties", payload.party_id),
            ("opportunity_id", "opportunities", payload.opportunity_id),
            ("project_id", "projects", payload.project_id),
        ):
            if value and not connection.execute(f"SELECT 1 FROM {table} WHERE id = ?", (value,)).fetchone():
                raise HTTPException(status_code=404, detail=f"{field_name} no encontrado.")
        for date_field, date_value in (("occurred_at", payload.occurred_at), ("next_action_due", payload.next_action_due)):
            if date_value:
                try:
                    date.fromisoformat(date_value[:10])
                except ValueError as exc:
                    raise HTTPException(status_code=422, detail=f"{date_field} debe comenzar con YYYY-MM-DD.") from exc
        activity_id = _id()
        with connection:
            connection.execute(
                """INSERT INTO crm_activities
                   (id, party_id, opportunity_id, project_id, activity_type, occurred_at,
                    summary, owner, next_action, next_action_due)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (activity_id, payload.party_id, payload.opportunity_id, payload.project_id,
                 payload.activity_type, payload.occurred_at, payload.summary, payload.owner,
                 payload.next_action, payload.next_action_due),
            )
            _audit(connection, payload.owner, "crm_activity.created", "crm_activity", activity_id)
        return dict(connection.execute("SELECT * FROM crm_activities WHERE id = ?", (activity_id,)).fetchone())

    @app.get("/crm/activities")
    def list_crm_activities(opportunity_id: str | None = None, project_id: str | None = None,
                             party_id: str | None = None, status: str | None = None,
                             connection: sqlite3.Connection = DB):
        clauses, params = [], []
        for key, value in (("opportunity_id", opportunity_id), ("project_id", project_id),
                           ("party_id", party_id), ("status", status)):
            if value:
                clauses.append(f"{key} = ?")
                params.append(value)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = connection.execute(
            "SELECT * FROM crm_activities" + where + " ORDER BY occurred_at DESC", params
        ).fetchall()
        return [dict(row) for row in rows]

    @app.post("/contracts/{contract_id}/changes", status_code=201)
    def create_contract_change(contract_id: str, payload: ContractChangeCreate,
                               connection: sqlite3.Connection = DB):
        contract = connection.execute("SELECT * FROM contracts WHERE id = ?", (contract_id,)).fetchone()
        if not contract:
            raise HTTPException(status_code=404, detail="Contrato no encontrado.")
        amount_delta = _decimal(payload.amount_delta, "amount_delta")
        currency = payload.currency.upper()
        if currency != contract["currency"]:
            raise HTTPException(status_code=422, detail="La moneda de la orden de cambio debe coincidir con la del contrato.")
        change_number = connection.execute(
            "SELECT COALESCE(MAX(change_number), 0) + 1 AS next_number FROM contract_changes WHERE contract_id = ?",
            (contract_id,),
        ).fetchone()["next_number"]
        change_id = _id()
        with connection:
            connection.execute(
                """INSERT INTO contract_changes
                   (id, contract_id, change_number, description, amount_delta, currency, requested_date)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (change_id, contract_id, change_number, payload.description,
                 str(amount_delta), currency, payload.requested_date),
            )
            _audit(connection, "local-user", "contract_change.created", "contract_change", change_id)
        return dict(connection.execute("SELECT * FROM contract_changes WHERE id = ?", (change_id,)).fetchone())

    @app.get("/contracts/{contract_id}/changes")
    def list_contract_changes(contract_id: str, connection: sqlite3.Connection = DB):
        rows = connection.execute(
            "SELECT * FROM contract_changes WHERE contract_id = ? ORDER BY change_number",
            (contract_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    @app.post("/contract-changes/{change_id}/review")
    def review_contract_change(change_id: str, payload: ContractChangeReview,
                               connection: sqlite3.Connection = DB):
        change = connection.execute("SELECT * FROM contract_changes WHERE id = ?", (change_id,)).fetchone()
        if not change:
            raise HTTPException(status_code=404, detail="Orden de cambio no encontrada.")
        if change["status"] != "proposed":
            raise HTTPException(status_code=409, detail="La orden ya fue revisada.")
        with connection:
            connection.execute(
                """UPDATE contract_changes SET status = ?, approved_by = ?,
                   approved_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?""",
                (payload.decision, payload.reviewer, change_id),
            )
            _audit(connection, payload.reviewer, "contract_change.reviewed", "contract_change",
                   change_id, {"decision": payload.decision})
        return dict(connection.execute("SELECT * FROM contract_changes WHERE id = ?", (change_id,)).fetchone())

    @app.post("/contract-changes/{change_id}/sign")
    def sign_contract_change(change_id: str, payload: ContractChangeSign,
                             connection: sqlite3.Connection = DB):
        change = connection.execute("SELECT * FROM contract_changes WHERE id = ?", (change_id,)).fetchone()
        if not change:
            raise HTTPException(status_code=404, detail="Orden de cambio no encontrada.")
        if change["status"] != "approved":
            raise HTTPException(status_code=409, detail="Solo se pueden firmar órdenes aprobadas.")
        try:
            date.fromisoformat(payload.signed_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="signed_date debe usar YYYY-MM-DD.") from exc
        with connection:
            connection.execute(
                "UPDATE contract_changes SET status = 'signed', signed_date = ? WHERE id = ?",
                (payload.signed_date, change_id),
            )
            _audit(connection, payload.signed_by, "contract_change.signed", "contract_change", change_id)
        return dict(connection.execute("SELECT * FROM contract_changes WHERE id = ?", (change_id,)).fetchone())

    @app.get("/contracts/{contract_id}/value")
    def contract_value(contract_id: str, connection: sqlite3.Connection = DB):
        contract = connection.execute("SELECT * FROM contracts WHERE id = ?", (contract_id,)).fetchone()
        if not contract:
            raise HTTPException(status_code=404, detail="Contrato no encontrado.")
        changes = connection.execute(
            "SELECT amount_delta FROM contract_changes WHERE contract_id = ? AND status = 'signed'",
            (contract_id,),
        ).fetchall()
        original = Decimal(contract["signed_amount"])
        change_total = sum((Decimal(row["amount_delta"]) for row in changes), Decimal("0"))
        return {"contract_id": contract_id, "currency": contract["currency"],
                "original_fee": str(original), "signed_changes_total": str(change_total),
                "current_contract_value": str(original + change_total)}

    @app.post("/milestones/{milestone_id}/status")
    def update_milestone_status(milestone_id: str, payload: MilestoneStatusUpdate,
                                connection: sqlite3.Connection = DB):
        milestone = connection.execute("SELECT * FROM milestones WHERE id = ?", (milestone_id,)).fetchone()
        if not milestone:
            raise HTTPException(status_code=404, detail="Hito no encontrado.")
        allowed = {"planned": {"in_progress", "cancelled"}, "in_progress": {"accepted", "cancelled"}}
        if payload.status not in allowed.get(milestone["status"], set()):
            raise HTTPException(status_code=409, detail="Transición de hito no permitida.")
        with connection:
            connection.execute("UPDATE milestones SET status = ? WHERE id = ?",
                               (payload.status, milestone_id))
            _audit(connection, "local-user", "milestone.status_changed", "milestone", milestone_id,
                   {"status": payload.status})
        return dict(connection.execute("SELECT * FROM milestones WHERE id = ?", (milestone_id,)).fetchone())

    @app.post("/projects/{project_id}/milestones/{milestone_id}/bill", status_code=201)
    def bill_milestone(project_id: str, milestone_id: str,
                       connection: sqlite3.Connection = DB):
        milestone = connection.execute(
            """SELECT m.*, p.contract_id, c.party_id
               FROM milestones m JOIN projects p ON p.id = m.project_id
               JOIN contracts c ON c.id = p.contract_id
               WHERE m.id = ? AND p.id = ?""",
            (milestone_id, project_id),
        ).fetchone()
        if not milestone:
            raise HTTPException(status_code=404, detail="Hito no encontrado en ese proyecto.")
        if milestone["status"] != "accepted":
            raise HTTPException(status_code=409, detail="Solo se pueden facturar hitos aceptados.")
        if not milestone["fee_amount"] or not milestone["currency"]:
            raise HTTPException(status_code=422, detail="El hito requiere importe y moneda.")
        amount = _decimal(milestone["fee_amount"], "fee_amount", minimum=Decimal("0.01"))
        item_id, event_id = _id(), _id()
        try:
            with connection:
                connection.execute(
                    """INSERT INTO financial_items
                       (id, direction, party_id, project_id, description, amount,
                        open_balance, currency, due_date)
                       VALUES (?, 'receivable', ?, ?, ?, ?, ?, ?, ?)""",
                    (item_id, milestone["party_id"], project_id,
                     f"Facturación de hito: {milestone['name']}", str(amount), str(amount),
                     milestone["currency"], milestone["due_date"]),
                )
                connection.execute(
                    """INSERT INTO billing_events
                       (id, milestone_id, financial_item_id, project_id, event_date, amount, currency)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (event_id, milestone_id, item_id, project_id, date.today().isoformat(),
                     str(amount), milestone["currency"]),
                )
                connection.execute(
                    "UPDATE milestones SET status = 'billed' WHERE id = ?", (milestone_id,)
                )
                _audit(connection, "local-user", "milestone.billed", "milestone", milestone_id,
                       {"financial_item_id": item_id, "billing_event_id": event_id})
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail="El hito ya fue facturado o existe una cuenta vinculada.") from exc
        return {"billing_event_id": event_id, "milestone_id": milestone_id,
                "financial_item_id": item_id, "amount": str(amount),
                "currency": milestone["currency"], "status": "billed"}

    @app.get("/billing-events")
    def list_billing_events(project_id: str | None = None,
                            connection: sqlite3.Connection = DB):
        if project_id:
            rows = connection.execute(
                "SELECT * FROM billing_events WHERE project_id = ? ORDER BY event_date DESC",
                (project_id,),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM billing_events ORDER BY event_date DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    @app.post("/exchange-rates", status_code=201)
    def create_exchange_rate(payload: FXRateCreate, connection: sqlite3.Connection = DB):
        if payload.from_currency.upper() == payload.to_currency.upper():
            raise HTTPException(status_code=422, detail="Las monedas de origen y destino deben ser distintas.")
        rate = _decimal(payload.rate, "rate", minimum=Decimal("0.00000001"))
        try:
            date.fromisoformat(payload.rate_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="rate_date debe usar YYYY-MM-DD.") from exc
        rate_id = _id()
        try:
            with connection:
                connection.execute(
                    """INSERT INTO exchange_rates
                       (id, from_currency, to_currency, rate_date, rate, rate_type, source)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (rate_id, payload.from_currency.upper(), payload.to_currency.upper(),
                     payload.rate_date, str(rate), payload.rate_type, payload.source),
                )
                _audit(connection, "local-user", "exchange_rate.created", "exchange_rate", rate_id)
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail="Ya existe ese tipo de cambio para la fecha y fuente.") from exc
        return dict(connection.execute("SELECT * FROM exchange_rates WHERE id = ?", (rate_id,)).fetchone())

    @app.post("/exchange-rates/{rate_id}/review")
    def review_exchange_rate(rate_id: str, payload: FXRateReview,
                             connection: sqlite3.Connection = DB):
        rate = connection.execute("SELECT * FROM exchange_rates WHERE id = ?", (rate_id,)).fetchone()
        if not rate:
            raise HTTPException(status_code=404, detail="Tipo de cambio no encontrado.")
        if rate["status"] != "pending":
            raise HTTPException(status_code=409, detail="El tipo de cambio ya fue revisado.")
        with connection:
            connection.execute(
                """UPDATE exchange_rates SET status = ?, verified_by = ?,
                   verified_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?""",
                (payload.decision, payload.reviewer, rate_id),
            )
            _audit(connection, payload.reviewer, "exchange_rate.reviewed", "exchange_rate",
                   rate_id, {"decision": payload.decision})
        return dict(connection.execute("SELECT * FROM exchange_rates WHERE id = ?", (rate_id,)).fetchone())

    @app.get("/exchange-rates")
    def get_exchange_rates(from_currency: str = Query(min_length=3, max_length=3),
                           to_currency: str = Query(min_length=3, max_length=3),
                           rate_type: str = Query(default="accounting"),
                           on_date: str = Query(default_factory=lambda: date.today().isoformat()),
                           connection: sqlite3.Connection = DB):
        try:
            date.fromisoformat(on_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="on_date debe usar YYYY-MM-DD.") from exc
        rows = connection.execute(
            """SELECT * FROM exchange_rates WHERE from_currency = ? AND to_currency = ?
               AND rate_type = ? AND status = 'approved' AND rate_date <= ?
               ORDER BY rate_date DESC LIMIT 1""",
            (from_currency.upper(), to_currency.upper(), rate_type, on_date),
        ).fetchall()
        return [dict(row) for row in rows]



    @app.post("/accounts", status_code=201)
    def create_account(payload: AccountCreate, connection: sqlite3.Connection = DB):
        if payload.parent_code and not connection.execute(
            "SELECT 1 FROM accounts WHERE code = ?", (payload.parent_code,)
        ).fetchone():
            raise HTTPException(status_code=404, detail="Cuenta padre no encontrada.")
        account_id = _id()
        try:
            with connection:
                connection.execute(
                    """INSERT INTO accounts
                       (id, code, name, account_class, parent_code, description,
                        pcge_version, is_postable)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (account_id, payload.code, payload.name, payload.account_class,
                     payload.parent_code, payload.description, payload.pcge_version,
                     1 if payload.is_postable else 0),
                )
                _audit(connection, "local-user", "account.created", "account", account_id,
                       {"code": payload.code, "pcge_version": payload.pcge_version})
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail="El código de cuenta ya existe o la cuenta padre es inválida.") from exc
        return dict(connection.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone())

    @app.get("/accounts")
    def list_accounts(account_class: str | None = None, active: bool = True,
                      connection: sqlite3.Connection = DB):
        clauses, params = ["active = ?"], [1 if active else 0]
        if account_class:
            clauses.append("account_class = ?")
            params.append(account_class)
        rows = connection.execute(
            "SELECT * FROM accounts WHERE " + " AND ".join(clauses) + " ORDER BY code",
            params,
        ).fetchall()
        return [dict(row) for row in rows]

    @app.post("/journal-entries", status_code=201)
    def create_journal_entry(payload: JournalEntryCreate,
                             connection: sqlite3.Connection = DB):
        try:
            date.fromisoformat(payload.entry_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="entry_date debe usar YYYY-MM-DD.") from exc
        prepared = []
        total_debit = Decimal("0")
        total_credit = Decimal("0")
        for index, line in enumerate(payload.lines, start=1):
            debit = _decimal(line.debit_pen, f"lines[{index}].debit_pen", minimum=Decimal("0"))
            credit = _decimal(line.credit_pen, f"lines[{index}].credit_pen", minimum=Decimal("0"))
            if (debit > 0) == (credit > 0):
                raise HTTPException(status_code=422, detail=f"Línea {index}: debe tener débito o crédito, no ambos ni ninguno.")
            account = connection.execute(
                "SELECT * FROM accounts WHERE code = ? AND active = 1", (line.account_code,)
            ).fetchone()
            if not account:
                raise HTTPException(status_code=404, detail=f"Línea {index}: cuenta contable no encontrada o inactiva.")
            if not account["is_postable"]:
                raise HTTPException(status_code=422, detail=f"Línea {index}: la cuenta no admite movimientos.")
            if line.party_id and not connection.execute(
                "SELECT 1 FROM parties WHERE id = ?", (line.party_id,)
            ).fetchone():
                raise HTTPException(status_code=404, detail=f"Línea {index}: tercero no encontrado.")
            if line.project_id and not connection.execute(
                "SELECT 1 FROM projects WHERE id = ?", (line.project_id,)
            ).fetchone():
                raise HTTPException(status_code=404, detail=f"Línea {index}: proyecto no encontrado.")
            original_amount = None
            exchange_rate = None
            if line.original_amount is not None:
                original_amount = str(_decimal(line.original_amount, f"lines[{index}].original_amount", minimum=Decimal("0")))
            if line.exchange_rate is not None:
                exchange_rate = str(_decimal(line.exchange_rate, f"lines[{index}].exchange_rate", minimum=Decimal("0.00000001")))
            if line.original_currency.upper() != "PEN" and (original_amount is None or exchange_rate is None):
                raise HTTPException(status_code=422, detail=f"Línea {index}: moneda extranjera requiere importe original y tipo de cambio documentado.")
            prepared.append((account["id"], line.description, str(debit), str(credit),
                             line.original_currency.upper(), original_amount, exchange_rate,
                             line.party_id, line.project_id))
            total_debit += debit
            total_credit += credit
        if total_debit <= 0 or total_credit <= 0 or total_debit != total_credit:
            raise HTTPException(status_code=422, detail=f"Asiento descuadrado: débitos {total_debit} y créditos {total_credit} deben ser iguales y mayores que cero.")
        entry_id = _id()
        try:
            with connection:
                connection.execute(
                    """INSERT INTO journal_entries
                       (id, entry_date, description, reference, created_by, source_type, source_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (entry_id, payload.entry_date, payload.description, payload.reference,
                     payload.created_by, payload.source_type, payload.source_id),
                )
                for line_number, values in enumerate(prepared, start=1):
                    connection.execute(
                        """INSERT INTO journal_lines
                           (id, journal_entry_id, line_number, account_id, description,
                            debit_pen, credit_pen, original_currency, original_amount,
                            exchange_rate, party_id, project_id)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (_id(), entry_id, line_number, *values),
                    )
                _audit(connection, payload.created_by, "journal.drafted", "journal_entry", entry_id,
                       {"debit_total_pen": str(total_debit), "credit_total_pen": str(total_credit)})
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail="No se pudo crear el asiento; revisa las referencias.") from exc
        return get_journal_entry(entry_id, connection)

    def get_journal_entry(entry_id: str, connection: sqlite3.Connection):
        entry = connection.execute("SELECT * FROM journal_entries WHERE id = ?", (entry_id,)).fetchone()
        if not entry:
            raise HTTPException(status_code=404, detail="Asiento no encontrado.")
        result = dict(entry)
        result["lines"] = [dict(row) for row in connection.execute(
            """SELECT jl.*, a.code AS account_code, a.name AS account_name
               FROM journal_lines jl JOIN accounts a ON a.id = jl.account_id
               WHERE jl.journal_entry_id = ? ORDER BY jl.line_number""",
            (entry_id,),
        ).fetchall()]
        result["debit_total_pen"] = str(sum((Decimal(x["debit_pen"]) for x in result["lines"]), Decimal("0")))
        result["credit_total_pen"] = str(sum((Decimal(x["credit_pen"]) for x in result["lines"]), Decimal("0")))
        return result

    @app.get("/journal-entries/{entry_id}")
    def read_journal_entry(entry_id: str, connection: sqlite3.Connection = DB):
        return get_journal_entry(entry_id, connection)

    @app.get("/journal-entries")
    def list_journal_entries(status: str | None = None, connection: sqlite3.Connection = DB):
        if status:
            rows = connection.execute(
                "SELECT * FROM journal_entries WHERE status = ? ORDER BY entry_date DESC, created_at DESC",
                (status,),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM journal_entries ORDER BY entry_date DESC, created_at DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    @app.post("/journal-entries/{entry_id}/review")
    def review_journal_entry(entry_id: str, payload: JournalReview,
                             connection: sqlite3.Connection = DB):
        entry = connection.execute("SELECT * FROM journal_entries WHERE id = ?", (entry_id,)).fetchone()
        if not entry:
            raise HTTPException(status_code=404, detail="Asiento no encontrado.")
        if entry["status"] != "draft":
            raise HTTPException(status_code=409, detail="Solo se revisan asientos en borrador.")
        with connection:
            connection.execute(
                """UPDATE journal_entries SET status = 'reviewed', reviewed_by = ?,
                   reviewed_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?""",
                (payload.reviewer, entry_id),
            )
            _audit(connection, payload.reviewer, "journal.reviewed", "journal_entry", entry_id)
        return get_journal_entry(entry_id, connection)

    @app.post("/journal-entries/{entry_id}/approve")
    def approve_journal_entry(entry_id: str, payload: JournalApproval,
                              connection: sqlite3.Connection = DB):
        entry = connection.execute("SELECT * FROM journal_entries WHERE id = ?", (entry_id,)).fetchone()
        if not entry:
            raise HTTPException(status_code=404, detail="Asiento no encontrado.")
        if entry["status"] != "reviewed":
            raise HTTPException(status_code=409, detail="Solo se aprueban asientos revisados.")
        if entry["reviewed_by"] == payload.approver:
            raise HTTPException(status_code=409, detail="El aprobador debe ser distinto del revisor.")
        with connection:
            connection.execute(
                """UPDATE journal_entries SET status = 'approved', approved_by = ?,
                   approved_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?""",
                (payload.approver, entry_id),
            )
            _audit(connection, payload.approver, "journal.approved", "journal_entry", entry_id)
        return get_journal_entry(entry_id, connection)

    @app.post("/journal-entries/{entry_id}/post")
    def post_journal_entry(entry_id: str, payload: JournalPost,
                           connection: sqlite3.Connection = DB):
        entry = connection.execute("SELECT * FROM journal_entries WHERE id = ?", (entry_id,)).fetchone()
        if not entry:
            raise HTTPException(status_code=404, detail="Asiento no encontrado.")
        if entry["status"] != "approved":
            raise HTTPException(status_code=409, detail="Solo se contabilizan asientos aprobados.")
        if payload.poster in (entry["reviewed_by"], entry["approved_by"]):
            raise HTTPException(status_code=409, detail="La contabilización requiere una persona distinta del revisor y aprobador.")
        with connection:
            next_number = connection.execute(
                "SELECT COALESCE(MAX(entry_number), 0) + 1 AS next_number FROM journal_entries"
            ).fetchone()["next_number"]
            connection.execute(
                """UPDATE journal_entries SET status = 'posted', posted_by = ?, posted_at = ?,
                   entry_number = ? WHERE id = ?""",
                (payload.poster, datetime.now(timezone.utc).isoformat(), next_number, entry_id),
            )
            if entry["reversal_of"]:
                connection.execute(
                    "UPDATE journal_entries SET status = 'reversed' WHERE id = ?",
                    (entry["reversal_of"],),
                )
            _audit(connection, payload.poster, "journal.posted", "journal_entry", entry_id,
                   {"entry_number": next_number})
        return get_journal_entry(entry_id, connection)

    @app.post("/journal-entries/{entry_id}/reverse", status_code=201)
    def reverse_journal_entry(entry_id: str, payload: JournalReversalCreate,
                              connection: sqlite3.Connection = DB):
        original = connection.execute("SELECT * FROM journal_entries WHERE id = ?", (entry_id,)).fetchone()
        if not original:
            raise HTTPException(status_code=404, detail="Asiento original no encontrado.")
        if original["status"] != "posted":
            raise HTTPException(status_code=409, detail="Solo se revierten asientos contabilizados.")
        if connection.execute("SELECT 1 FROM journal_entries WHERE reversal_of = ?", (entry_id,)).fetchone():
            raise HTTPException(status_code=409, detail="El asiento ya tiene un asiento de reversión.")
        # Validate the reversal through the same balanced-entry path, with inverse debit/credit lines.
        reversed_lines = []
        for line in connection.execute(
            "SELECT jl.*, a.code AS account_code FROM journal_lines jl JOIN accounts a ON a.id = jl.account_id WHERE journal_entry_id = ? ORDER BY line_number",
            (entry_id,),
        ).fetchall():
            reversed_lines.append({
                "account_code": line["account_code"],
                "description": line["description"],
                "debit_pen": line["credit_pen"],
                "credit_pen": line["debit_pen"],
                "original_currency": line["original_currency"],
                "original_amount": line["original_amount"],
                "exchange_rate": line["exchange_rate"],
                "party_id": line["party_id"],
                "project_id": line["project_id"],
            })
        try:
            date.fromisoformat(payload.entry_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="entry_date debe usar YYYY-MM-DD.") from exc
        reversal_payload = JournalEntryCreate(
            entry_date=payload.entry_date,
            description=payload.description,
            reference=payload.reference,
            created_by=payload.created_by,
            source_type="journal_reversal",
            source_id=entry_id,
            lines=[JournalLineInput(**line) for line in reversed_lines],
        )
        created = create_journal_entry(reversal_payload, connection)
        reversal_id = created["id"]
        with connection:
            connection.execute("UPDATE journal_entries SET reversal_of = ? WHERE id = ?",
                               (entry_id, reversal_id))
            _audit(connection, payload.created_by, "journal.reversal_drafted", "journal_entry",
                   reversal_id, {"reverses": entry_id})
        return get_journal_entry(reversal_id, connection)

    @app.get("/reports/trial-balance")
    def trial_balance(on_date: str = Query(default_factory=lambda: date.today().isoformat()),
                      connection: sqlite3.Connection = DB):
        try:
            date.fromisoformat(on_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="on_date debe usar YYYY-MM-DD.") from exc
        rows = connection.execute(
            """SELECT a.code, a.name, a.account_class, jl.debit_pen, jl.credit_pen
               FROM journal_lines jl
               JOIN journal_entries je ON je.id = jl.journal_entry_id
               JOIN accounts a ON a.id = jl.account_id
               WHERE je.status IN ('posted','reversed') AND je.entry_date <= ?
               ORDER BY a.code, je.entry_date, je.entry_number, jl.line_number""",
            (on_date,),
        ).fetchall()
        account_totals: dict[str, dict[str, Any]] = {}
        total_debit = Decimal("0")
        total_credit = Decimal("0")
        for row in rows:
            bucket = account_totals.setdefault(row["code"], {
                "account_code": row["code"],
                "account_name": row["name"],
                "account_class": row["account_class"],
                "debit": Decimal("0"),
                "credit": Decimal("0"),
            })
            debit = Decimal(row["debit_pen"])
            credit = Decimal(row["credit_pen"])
            bucket["debit"] += debit
            bucket["credit"] += credit
            total_debit += debit
            total_credit += credit
        result = []
        for code in sorted(account_totals):
            bucket = account_totals[code]
            net = bucket["debit"] - bucket["credit"]
            result.append({
                "account_code": bucket["account_code"],
                "account_name": bucket["account_name"],
                "account_class": bucket["account_class"],
                "debit_total_pen": str(bucket["debit"]),
                "credit_total_pen": str(bucket["credit"]),
                "net_debit_pen": str(max(net, Decimal("0"))),
                "net_credit_pen": str(max(-net, Decimal("0"))),
            })
        return {
            "as_of": on_date, "currency": "PEN", "accounts": result,
            "total_debit_pen": str(total_debit), "total_credit_pen": str(total_credit),
            "balanced": total_debit == total_credit,
        }

    @app.get("/reports/general-ledger/{account_code}")
    def general_ledger(account_code: str, from_date: str | None = None,
                       to_date: str | None = None,
                       connection: sqlite3.Connection = DB):
        account = connection.execute("SELECT * FROM accounts WHERE code = ?", (account_code,)).fetchone()
        if not account:
            raise HTTPException(status_code=404, detail="Cuenta contable no encontrada.")
        try:
            if from_date:
                date.fromisoformat(from_date)
            if to_date:
                date.fromisoformat(to_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Fechas deben usar YYYY-MM-DD.") from exc
        if from_date and to_date and from_date > to_date:
            raise HTTPException(status_code=422, detail="from_date no puede ser posterior a to_date.")
        opening = connection.execute(
            """SELECT COALESCE(SUM(CAST(jl.debit_pen AS NUMERIC) - CAST(jl.credit_pen AS NUMERIC)), 0)
               FROM journal_lines jl JOIN journal_entries je ON je.id = jl.journal_entry_id
               WHERE jl.account_id = ? AND je.status IN ('posted','reversed') AND (? IS NULL OR je.entry_date < ?)""",
            (account["id"], from_date, from_date),
        ).fetchone()[0]
        clauses = ["jl.account_id = ?", "je.status IN ('posted','reversed')"]
        params = [account["id"]]
        if from_date:
            clauses.append("je.entry_date >= ?")
            params.append(from_date)
        if to_date:
            clauses.append("je.entry_date <= ?")
            params.append(to_date)
        rows = connection.execute(
            """SELECT je.entry_number, je.entry_date, je.description AS entry_description,
                      jl.description AS line_description, jl.debit_pen, jl.credit_pen, jl.project_id
               FROM journal_lines jl JOIN journal_entries je ON je.id = jl.journal_entry_id
               WHERE """ + " AND ".join(clauses) + " ORDER BY je.entry_date, je.entry_number, jl.line_number",
            params,
        ).fetchall()
        balance = Decimal(str(opening or 0))
        result = []
        for row in rows:
            balance += Decimal(row["debit_pen"]) - Decimal(row["credit_pen"])
            result.append({
                **dict(row),
                "running_net_debit_pen": str(balance),
                "running_net_credit_pen": str(max(-balance, Decimal("0"))),
            })
        return {
            "account": {"code": account["code"], "name": account["name"], "class": account["account_class"]},
            "period": {"from": from_date, "to": to_date},
            "opening_net_debit_pen": str(opening or 0),
            "movements": result,
            "closing_net_debit_pen": str(max(balance, Decimal("0"))),
            "closing_net_credit_pen": str(max(-balance, Decimal("0"))),
        }



    @app.post("/document-imports", status_code=201)
    async def upload_document_import(file: UploadFile = File(...),
                                     created_by: str = Query(default="local-user", min_length=2, max_length=120),
                                     connection: sqlite3.Connection = DB):
        max_bytes = 15 * 1024 * 1024
        raw = await file.read(max_bytes + 1)
        if not raw:
            raise HTTPException(status_code=422, detail="El archivo está vacío.")
        if len(raw) > max_bytes:
            raise HTTPException(status_code=413, detail="El archivo supera el límite de 15 MB.")
        client_filename = (file.filename or "document").replace("\\", "/").split("/")[-1][:180]
        suffix = Path(client_filename).suffix.lower()
        mime = (file.content_type or "application/octet-stream").lower()
        if raw.startswith(b"%PDF-"):
            extension, source_kind = ".pdf", "pdf"
            if suffix and suffix != ".pdf":
                raise HTTPException(status_code=415, detail="La extensión no coincide con el contenido PDF.")
        elif raw.lstrip().startswith(b"<") and (suffix == ".xml" or "xml" in mime or mime == "application/octet-stream"):
            extension, source_kind = ".xml", "sunat_xml"
            if suffix and suffix != ".xml":
                raise HTTPException(status_code=415, detail="La extensión no coincide con el contenido XML.")
        else:
            raise HTTPException(status_code=415, detail="Solo se admiten archivos XML UBL y PDF.")
        sha256 = hashlib.sha256(raw).hexdigest()
        duplicate = connection.execute(
            "SELECT id, import_state FROM document_imports WHERE sha256 = ?", (sha256,)
        ).fetchone()
        if duplicate:
            raise HTTPException(status_code=409, detail={
                "message": "El mismo archivo ya fue importado.",
                "existing_import_id": duplicate["id"],
                "existing_state": duplicate["import_state"],
            })
        import_id = _id()
        storage_filename = f"{import_id}{extension}"
        storage_path = app.state.document_vault / storage_filename
        try:
            storage_path.write_bytes(raw)
        except OSError as exc:
            raise HTTPException(status_code=500, detail="No se pudo guardar el archivo en la bóveda local.") from exc

        extracted: dict[str, Any] = {}
        parser_name = None
        parser_version = None
        import_state = "needs_review"
        error_message = None
        if source_kind == "sunat_xml":
            parser_name, parser_version = "bbos-ubl-basic", "0.1.0"
            try:
                xml_text = raw.decode("utf-8-sig")
                extracted = parse_ubl_document(xml_text)
            except Exception as exc:
                import_state = "failed"
                error_message = f"{type(exc).__name__}: {exc}"
                extracted = {"requires_human_review": True, "parse_error": error_message}
        else:
            parser_name, parser_version = "pypdf-text", "0.1.0"
            try:
                reader = PdfReader(io.BytesIO(raw), strict=False)
                page_count = len(reader.pages)
                if page_count > 100:
                    raise ValueError("PDF supera el límite de 100 páginas.")
                text_parts = []
                for page in reader.pages:
                    page_text = page.extract_text() or ""
                    if page_text:
                        text_parts.append(page_text)
                full_text = "\n\n".join(text_parts)
                extracted = {
                    "page_count": page_count,
                    "text_available": bool(full_text.strip()),
                    "text_preview": full_text[:12000],
                    "extraction_method": "embedded_pdf_text_no_ocr",
                    "requires_human_review": True,
                    "manual_fallback_required": not bool(full_text.strip()),
                    "limitations": [
                        "La extracción de texto PDF no verifica datos ni totales.",
                        "No se ejecuta OCR en páginas escaneadas en esta versión.",
                        "El usuario debe contrastar todo campo con el documento original."
                    ],
                }
            except Exception as exc:
                import_state = "failed"
                error_message = f"{type(exc).__name__}: {exc}"
                extracted = {"requires_human_review": True, "parse_error": error_message}
        try:
            with connection:
                connection.execute(
                    """INSERT INTO document_imports
                       (id, original_filename, extension, mime_type, file_size, sha256,
                        storage_filename, source_kind, import_state, parser_name, parser_version,
                        extracted_json, error_message, created_by)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (import_id, client_filename, extension, mime, len(raw), sha256,
                     storage_filename, source_kind, import_state, parser_name, parser_version,
                     json.dumps(extracted, ensure_ascii=False, sort_keys=True), error_message, created_by),
                )
                _audit(connection, created_by, "document_import.received", "document_import",
                       import_id, {"source_kind": source_kind, "sha256": sha256,
                                   "import_state": import_state})
        except sqlite3.IntegrityError as exc:
            storage_path.unlink(missing_ok=True)
            raise HTTPException(status_code=409, detail="El archivo ya existe o no se pudo registrar.") from exc
        return {
            "id": import_id,
            "original_filename": client_filename,
            "source_kind": source_kind,
            "sha256": sha256,
            "file_size": len(raw),
            "import_state": import_state,
            "parser_name": parser_name,
            "extracted": extracted,
            "error_message": error_message,
            "approval_required": True,
        }

    @app.get("/document-imports")
    def list_document_imports(import_state: str | None = None,
                              connection: sqlite3.Connection = DB):
        if import_state:
            rows = connection.execute(
                "SELECT * FROM document_imports WHERE import_state = ? ORDER BY created_at DESC",
                (import_state,),
            ).fetchall()
        else:
            rows = connection.execute("SELECT * FROM document_imports ORDER BY created_at DESC").fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["extracted"] = json.loads(item.pop("extracted_json") or "{}")
            result.append(item)
        return result

    @app.get("/document-imports/{import_id}")
    def get_document_import(import_id: str, connection: sqlite3.Connection = DB):
        imported = connection.execute(
            "SELECT * FROM document_imports WHERE id = ?", (import_id,)
        ).fetchone()
        if not imported:
            raise HTTPException(status_code=404, detail="Importación documental no encontrada.")
        result = dict(imported)
        result["extracted"] = json.loads(result.pop("extracted_json") or "{}")
        result["stored_original_available"] = (app.state.document_vault / result["storage_filename"]).is_file()
        return result

    @app.get("/document-imports/{import_id}/original")
    def download_document_original(import_id: str, connection: sqlite3.Connection = DB):
        imported = connection.execute(
            "SELECT * FROM document_imports WHERE id = ?", (import_id,)
        ).fetchone()
        if not imported:
            raise HTTPException(status_code=404, detail="Importación documental no encontrada.")
        storage_path = app.state.document_vault / imported["storage_filename"]
        if not storage_path.is_file():
            raise HTTPException(status_code=404, detail="Archivo original no encontrado en la bóveda.")
        return FileResponse(
            storage_path,
            media_type=imported["mime_type"],
            filename=imported["original_filename"],
        )

    @app.post("/document-imports/{import_id}/approve", status_code=201)
    def approve_document_import(import_id: str, payload: DocumentImportApproval,
                                connection: sqlite3.Connection = DB):
        imported = connection.execute(
            "SELECT * FROM document_imports WHERE id = ?", (import_id,)
        ).fetchone()
        if not imported:
            raise HTTPException(status_code=404, detail="Importación documental no encontrada.")
        if imported["import_state"] not in ("parsed", "needs_review"):
            raise HTTPException(status_code=409, detail="La importación no está pendiente de aprobación.")
        for field_name in ("total_amount", "taxable_base", "igv_amount", "exchange_rate"):
            field_value = getattr(payload.document, field_name)
            if field_value is not None:
                _decimal(field_value, field_name, minimum=Decimal("0"))
        document_id = _id()
        try:
            with connection:
                connection.execute(
                    """INSERT INTO documents
                       (id, issuer_tax_id, receiver_tax_id, document_type, series, number,
                        issue_date, due_date, currency, exchange_rate, taxable_base, igv_amount,
                        total_amount, project_id, import_state, source_file_sha256,
                        source_file_path, parser_name, parser_version, reviewed_by, reviewed_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'approved', ?, ?, ?, ?,
                               ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'))""",
                    (document_id, payload.document.issuer_tax_id, payload.document.receiver_tax_id,
                     payload.document.document_type, payload.document.series, payload.document.number,
                     payload.document.issue_date, payload.document.due_date,
                     payload.document.currency.upper(), payload.document.exchange_rate,
                     payload.document.taxable_base, payload.document.igv_amount,
                     payload.document.total_amount, payload.document.project_id,
                     imported["sha256"], imported["storage_filename"],
                     imported["parser_name"], imported["parser_version"], payload.reviewer),
                )
                connection.execute(
                    """UPDATE document_imports SET import_state = 'approved',
                       linked_document_id = ?, reviewed_by = ?,
                       reviewed_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?""",
                    (document_id, payload.reviewer, import_id),
                )
                _audit(connection, payload.reviewer, "document_import.approved", "document_import",
                       import_id, {"document_id": document_id, "sha256": imported["sha256"]})
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail="Comprobante duplicado o referencia no válida.") from exc
        return dict(connection.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone())



    return app


app = create_app()
