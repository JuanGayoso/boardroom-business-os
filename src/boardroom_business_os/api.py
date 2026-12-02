"""Local API for the first BoardRoom Business OS MVP slice."""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from .database import connection_dependency, database_path, initialize
from .xml_import import parse_ubl_document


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


def create_app(db_path: str | Path | None = None) -> FastAPI:
    resolved_path = Path(db_path) if db_path is not None else database_path()
    initialize(resolved_path)
    app = FastAPI(
        title="BoardRoom Business OS",
        version="0.1.0",
        description="API local-first para empresas de servicios profesionales. "
                    "Los documentos y reglas requieren revisión humana.",
    )

    def db_dependency():
        yield from connection_dependency(resolved_path)

    DB = Depends(db_dependency)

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
        tables = ("parties", "opportunities", "contracts", "projects", "milestones",
                  "documents", "tax_rules", "audit_events")
        return {
            "format": "bbos-json-export-v1",
            "exported_at": date.today().isoformat(),
            "data": {
                table: [dict(row) for row in connection.execute(f"SELECT * FROM {table}")]
                for table in tables
            },
            "notice": "Interchange export; use the backup procedure for a complete database and document vault backup.",
        }

    return app


app = create_app()
