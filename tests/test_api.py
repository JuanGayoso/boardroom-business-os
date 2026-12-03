from fastapi.testclient import TestClient

from boardroom_business_os.api import create_app


def client_for(tmp_path):
    return TestClient(create_app(tmp_path / "test.sqlite3"))


def test_health_and_party_creation(tmp_path):
    client = client_for(tmp_path)
    assert client.get("/health").json()["status"] == "ok"
    response = client.post("/parties", json={
        "kind": "client", "name": "Cliente de prueba SAC",
        "tax_id": "20123456789", "country_code": "PE"
    })
    assert response.status_code == 201
    assert response.json()["name"] == "Cliente de prueba SAC"


def test_weighted_pipeline_and_conversion_removes_opportunity_from_pipeline(tmp_path):
    client = client_for(tmp_path)
    party = client.post("/parties", json={"kind": "client", "name": "Cliente Demo"}).json()
    opportunity = client.post("/opportunities", json={
        "party_id": party["id"], "name": "Diseño arquitectónico",
        "fee_amount": "100000.00", "currency": "PEN", "probability": "0.40"
    })
    assert opportunity.status_code == 201
    assert client.get("/reports/pipeline").json()[0]["weighted_amount"] == "40000.0000"

    converted = client.post(
        f"/opportunities/{opportunity.json()['id']}/convert",
        json={"project_name": "Proyecto Demo", "signed_amount": "95000.00"}
    )
    assert converted.status_code == 201
    assert client.get("/reports/pipeline").json() == []

    # Conversion is idempotency-protected by the opportunity state and unique contract key.
    again = client.post(
        f"/opportunities/{opportunity.json()['id']}/convert",
        json={"project_name": "Proyecto duplicado"}
    )
    assert again.status_code == 409


def test_manual_document_requires_review_and_duplicate_is_blocked(tmp_path):
    client = client_for(tmp_path)
    payload = {
        "issuer_tax_id": "20111111111", "receiver_tax_id": "20222222222",
        "document_type": "invoice", "series": "F001", "number": "123",
        "currency": "PEN", "total_amount": "1180.00",
        "taxable_base": "1000.00", "igv_amount": "180.00"
    }
    created = client.post("/documents/manual", json=payload)
    assert created.status_code == 201
    assert created.json()["import_state"] == "needs_review"
    duplicate = client.post("/documents/manual", json=payload)
    assert duplicate.status_code == 409

    approved = client.post(
        f"/documents/{created.json()['id']}/approve",
        json={"reviewer": "revisor de prueba"}
    )
    assert approved.status_code == 200
    assert approved.json()["import_state"] == "approved"


def test_tax_rule_only_active_after_human_approval_and_effective_date(tmp_path):
    client = client_for(tmp_path)
    rule = client.post("/tax/rules", json={
        "rule_type": "igv", "operation_code": "TEST_ONLY",
        "rate": "0.18", "effective_from": "2026-01-01",
        "source_url": "https://example.invalid/test-source"
    })
    assert rule.status_code == 201
    assert rule.json()["status"] == "draft"
    assert client.get("/tax/rules/active?rule_type=igv&on_date=2026-06-01").json() == []

    approved = client.post(
        f"/tax/rules/{rule.json()['id']}/approve",
        json={"reviewer": "contador de prueba", "verified_at": "2026-01-01"}
    )
    assert approved.status_code == 200
    assert client.get("/tax/rules/active?rule_type=igv&on_date=2026-06-01").json()[0]["id"] == rule.json()["id"]
    assert client.get("/tax/rules/active?rule_type=igv&on_date=2025-12-31").json() == []


def test_xml_parser_extracts_but_never_approves_and_rejects_unsafe_xml(tmp_path):
    client = client_for(tmp_path)
    xml = """<?xml version="1.0" encoding="UTF-8"?>
    <Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2">
      <ID>F001-123</ID><IssueDate>2026-12-01</IssueDate>
      <DocumentCurrencyCode>PEN</DocumentCurrencyCode>
      <AccountingSupplierParty><Party><PartyTaxScheme><CompanyID>20111111111</CompanyID></PartyTaxScheme></Party></AccountingSupplierParty>
      <AccountingCustomerParty><Party><PartyTaxScheme><CompanyID>20222222222</CompanyID></PartyTaxScheme></Party></AccountingCustomerParty>
      <TaxTotal><TaxAmount currencyID="PEN">180.00</TaxAmount></TaxTotal>
      <LegalMonetaryTotal><TaxExclusiveAmount currencyID="PEN">1000.00</TaxExclusiveAmount><PayableAmount currencyID="PEN">1180.00</PayableAmount></LegalMonetaryTotal>
    </Invoice>"""
    parsed = client.post("/documents/parse-xml", json={"xml_text": xml})
    assert parsed.status_code == 200
    assert parsed.json()["issuer_tax_id"] == "20111111111"
    assert parsed.json()["total_amount"] == "1180.00"
    assert parsed.json()["requires_human_review"] is True
    assert parsed.json()["import_state"] == "needs_review"

    unsafe = '<!DOCTYPE x [<!ENTITY secret SYSTEM "file:///etc/passwd">]><Invoice>&secret;</Invoice>'
    rejected = client.post("/documents/parse-xml", json={"xml_text": unsafe})
    assert rejected.status_code == 422


def test_partial_collection_reduces_receivable_balance(tmp_path):
    client = client_for(tmp_path)
    party = client.post("/parties", json={"kind": "client", "name": "Cliente cobranzas"}).json()
    item = client.post("/financial-items", json={
        "direction": "receivable", "party_id": party["id"],
        "description": "Honorarios por avance", "amount": "1000.00",
        "currency": "PEN", "due_date": "2026-12-20"
    })
    assert item.status_code == 201
    payment = client.post("/cash-transactions", json={
        "direction": "receipt", "transaction_date": "2026-12-02",
        "amount": "400.00", "currency": "PEN",
        "allocations": [{"financial_item_id": item.json()["id"], "amount": "400.00"}]
    })
    assert payment.status_code == 201
    assert payment.json()["unallocated_amount"] == "0.00"
    updated = client.get("/financial-items?direction=receivable").json()[0]
    assert updated["open_balance"] == "600.00"
    assert updated["status"] == "partial"


def test_payment_cannot_be_allocated_to_receivable_or_overpay(tmp_path):
    client = client_for(tmp_path)
    party = client.post("/parties", json={"kind": "supplier", "name": "Proveedor Demo"}).json()
    item = client.post("/financial-items", json={
        "direction": "payable", "party_id": party["id"],
        "description": "Servicio externo", "amount": "500.00", "currency": "PEN"
    }).json()
    mismatch = client.post("/cash-transactions", json={
        "direction": "receipt", "transaction_date": "2026-12-02",
        "amount": "100.00", "currency": "PEN",
        "allocations": [{"financial_item_id": item["id"], "amount": "100.00"}]
    })
    assert mismatch.status_code == 422
    overpay = client.post("/cash-transactions", json={
        "direction": "payment", "transaction_date": "2026-12-02",
        "amount": "600.00", "currency": "PEN",
        "allocations": [{"financial_item_id": item["id"], "amount": "600.00"}]
    })
    assert overpay.status_code == 409


def test_project_time_and_cost_are_excluded_until_approved(tmp_path):
    client = client_for(tmp_path)
    party = client.post("/parties", json={"kind": "client", "name": "Cliente Proyecto"}).json()
    opportunity = client.post("/opportunities", json={
        "party_id": party["id"], "name": "Expediente técnico",
        "fee_amount": "50000", "currency": "PEN", "probability": "0.8"
    }).json()
    converted = client.post(
        f"/opportunities/{opportunity['id']}/convert",
        json={"project_name": "Proyecto de prueba", "signed_amount": "50000"}
    ).json()
    project_id = converted["project_id"]

    hours = client.post(f"/projects/{project_id}/time-entries", json={
        "professional_name": "Arquitecto Demo", "work_date": "2026-12-01",
        "hours": "10", "cost_rate": "80", "currency": "PEN"
    }).json()
    cost = client.post(f"/projects/{project_id}/costs", json={
        "category": "Subconsultoría", "description": "Especialidad sanitaria",
        "amount": "1200", "currency": "PEN"
    }).json()
    initial = client.get("/reports/project-profitability").json()[0]
    assert initial["approved_direct_costs_by_currency"] == {}

    client.post(f"/time-entries/{hours['id']}/approve", json={"reviewer": "PM"})
    client.post(f"/project-costs/{cost['id']}/approve", json={"reviewer": "PM"})
    final = client.get("/reports/project-profitability").json()[0]
    assert final["approved_hours"] == "10"
    assert final["approved_direct_costs_by_currency"]["PEN"] == "2000"
    assert final["contract_fee_less_recorded_same_currency_costs"] == "48000"


def test_fee_receipt_and_detraction_review_records(tmp_path):
    client = client_for(tmp_path)
    rh = client.post("/documents/manual", json={
        "issuer_tax_id": "10444444444", "receiver_tax_id": "20111111111",
        "document_type": "receipt_for_fees", "series": "E001", "number": "77",
        "currency": "PEN", "total_amount": "2000.00"
    }).json()
    details = client.post(f"/documents/{rh['id']}/fee-receipt-details", json={
        "gross_amount": "2000", "withholding_amount": "160",
        "net_amount": "1840", "reviewer": "Contador"
    })
    assert details.status_code == 201

    invoice = client.post("/documents/manual", json={
        "issuer_tax_id": "20111111111", "receiver_tax_id": "20222222222",
        "document_type": "invoice", "series": "F001", "number": "999",
        "currency": "PEN", "total_amount": "10000"
    }).json()
    assessment = client.post(f"/documents/{invoice['id']}/service-tax-assessment", json={
        "classification": "export_candidate",
        "rationale": "Servicio contratado por cliente extranjero; requiere verificar los requisitos legales aplicables.",
        "evidence_reference": "Contrato y entregables"
    })
    assert assessment.status_code == 201
    assert assessment.json()["status"] == "needs_review"

    detraction = client.post(f"/documents/{invoice['id']}/detraction", json={
        "operation_code": "TO_BE_VERIFIED", "rate": "0.12",
        "base_amount": "10000", "expected_amount": "1200"
    })
    assert detraction.status_code == 201
    assert detraction.json()["status"] == "pending"
    deposit = client.post(f"/detractions/{detraction.json()['id']}/deposit", json={
        "deposited_amount": "1200", "deposit_date": "2026-12-02",
        "constancia_number": "CONST-TEST", "reviewer": "Finanzas"
    })
    assert deposit.status_code == 200
    assert deposit.json()["status"] == "deposited"


def test_proposal_versions_award_and_convert_opportunity_without_double_count(tmp_path):
    client = client_for(tmp_path)
    party = client.post("/parties", json={"kind": "client", "name": "Cliente propuesta"}).json()
    opportunity = client.post("/opportunities", json={
        "party_id": party["id"], "name": "Diseño integral",
        "fee_amount": "90000", "currency": "PEN", "probability": "0.5"
    }).json()

    first = client.post(f"/opportunities/{opportunity['id']}/proposals", json={
        "fee_amount": "88000", "currency": "PEN", "scope_text": "Anteproyecto"
    })
    second = client.post(f"/opportunities/{opportunity['id']}/proposals", json={
        "fee_amount": "95000", "currency": "PEN", "scope_text": "Proyecto integral"
    })
    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["version"] == 1
    assert second.json()["version"] == 2

    submitted = client.post(f"/proposals/{second.json()['id']}/status", json={
        "status": "submitted"
    })
    assert submitted.status_code == 200
    accepted = client.post(f"/proposals/{second.json()['id']}/accept-and-convert", json={
        "project_name": "Edificio de prueba", "signed_date": "2026-12-02"
    })
    assert accepted.status_code == 201
    assert client.get("/reports/pipeline").json() == []
    contract_value = client.get(f"/contracts/{accepted.json()['contract_id']}/value").json()
    assert contract_value["current_contract_value"] == "95000"


def test_crm_activities_and_signed_contract_change_value(tmp_path):
    client = client_for(tmp_path)
    party = client.post("/parties", json={"kind": "client", "name": "Cliente contrato"}).json()
    opportunity = client.post("/opportunities", json={
        "party_id": party["id"], "name": "Expediente",
        "fee_amount": "100000", "currency": "PEN", "probability": "0.7"
    }).json()
    converted = client.post(f"/opportunities/{opportunity['id']}/convert", json={
        "project_name": "Proyecto con cambios"
    }).json()

    activity = client.post("/crm/activities", json={
        "party_id": party["id"], "opportunity_id": opportunity["id"],
        "activity_type": "meeting", "occurred_at": "2026-12-02",
        "summary": "Reunión de coordinación comercial",
        "owner": "CMO", "next_action": "Enviar propuesta", "next_action_due": "2026-12-05"
    })
    assert activity.status_code == 201
    assert len(client.get(f"/crm/activities?opportunity_id={opportunity['id']}").json()) == 1

    change = client.post(f"/contracts/{converted['contract_id']}/changes", json={
        "description": "Ampliación de alcance", "amount_delta": "15000",
        "currency": "PEN", "requested_date": "2026-12-02"
    })
    assert change.status_code == 201
    before = client.get(f"/contracts/{converted['contract_id']}/value").json()
    assert before["current_contract_value"] == "100000"

    approved = client.post(f"/contract-changes/{change.json()['id']}/review", json={
        "reviewer": "Director", "decision": "approved"
    })
    assert approved.status_code == 200
    still_unsigned = client.get(f"/contracts/{converted['contract_id']}/value").json()
    assert still_unsigned["current_contract_value"] == "100000"

    signed = client.post(f"/contract-changes/{change.json()['id']}/sign", json={
        "signed_by": "Director", "signed_date": "2026-12-03"
    })
    assert signed.status_code == 200
    after = client.get(f"/contracts/{converted['contract_id']}/value").json()
    assert after["current_contract_value"] == "115000"


def test_milestone_billing_partial_and_full_collection_updates_status(tmp_path):
    client = client_for(tmp_path)
    party = client.post("/parties", json={"kind": "client", "name": "Cliente hito"}).json()
    opportunity = client.post("/opportunities", json={
        "party_id": party["id"], "name": "Consultoría",
        "fee_amount": "40000", "currency": "PEN", "probability": "0.9"
    }).json()
    converted = client.post(f"/opportunities/{opportunity['id']}/convert", json={
        "project_name": "Proyecto hitos"
    }).json()
    project_id = converted["project_id"]
    milestone = client.post(f"/projects/{project_id}/milestones", json={
        "name": "Entrega de anteproyecto", "fee_amount": "20000",
        "currency": "PEN", "due_date": "2026-12-20"
    }).json()

    assert client.post(f"/milestones/{milestone['id']}/status",
                       json={"status": "in_progress"}).status_code == 200
    accepted = client.post(f"/milestones/{milestone['id']}/status",
                           json={"status": "accepted"})
    assert accepted.status_code == 200
    billed = client.post(f"/projects/{project_id}/milestones/{milestone['id']}/bill")
    assert billed.status_code == 201
    item_id = billed.json()["financial_item_id"]

    partial = client.post("/cash-transactions", json={
        "direction": "receipt", "transaction_date": "2026-12-22",
        "amount": "8000", "currency": "PEN",
        "allocations": [{"financial_item_id": item_id, "amount": "8000"}]
    })
    assert partial.status_code == 201
    assert client.get("/billing-events").json()[0]["status"] == "billed"
    assert client.get(f"/financial-items?direction=receivable").json()[0]["open_balance"] == "12000"

    final = client.post("/cash-transactions", json={
        "direction": "receipt", "transaction_date": "2026-12-24",
        "amount": "12000", "currency": "PEN",
        "allocations": [{"financial_item_id": item_id, "amount": "12000"}]
    })
    assert final.status_code == 201
    assert client.get("/billing-events").json()[0]["status"] == "paid"
    milestone_rows = client.get("/billing-events").json()
    assert milestone_rows[0]["status"] == "paid"


def test_exchange_rate_pending_is_not_returned_until_approved_and_date_matches(tmp_path):
    client = client_for(tmp_path)
    rate = client.post("/exchange-rates", json={
        "from_currency": "USD", "to_currency": "PEN",
        "rate_date": "2026-12-01", "rate": "3.75",
        "rate_type": "accounting", "source": "Fuente oficial de prueba"
    })
    assert rate.status_code == 201
    pending = client.get("/exchange-rates?from_currency=USD&to_currency=PEN&rate_type=accounting&on_date=2026-12-02")
    assert pending.json() == []

    approved = client.post(f"/exchange-rates/{rate.json()['id']}/review", json={
        "reviewer": "Contador", "decision": "approved"
    })
    assert approved.status_code == 200
    found = client.get("/exchange-rates?from_currency=USD&to_currency=PEN&rate_type=accounting&on_date=2026-12-02")
    assert len(found.json()) == 1
    assert found.json()[0]["rate"] == "3.75"
    before = client.get("/exchange-rates?from_currency=USD&to_currency=PEN&rate_type=accounting&on_date=2026-11-30")
    assert before.json() == []


def test_local_dashboard_is_served_without_external_assets(tmp_path):
    client = client_for(tmp_path)
    response = client.get("/")
    assert response.status_code == 200
    assert "BoardRoom Business OS" in response.text
    assert "Claude Project" in response.text
    assert "BBOS_LLM_API_KEY" in response.text
    assert 'id="run-review"' not in response.text
    assert 'fetch(path' in response.text


def test_bank_statement_csv_suggests_and_confirms_manual_match(tmp_path):
    client = client_for(tmp_path)
    account = client.post("/bank-accounts", json={
        "bank_name": "Banco de prueba", "account_label": "Cuenta operativa",
        "currency": "PEN", "account_last4": "1234"
    })
    assert account.status_code == 201
    party = client.post("/parties", json={"kind": "client", "name": "Cliente cobro banco"}).json()
    receivable = client.post("/financial-items", json={
        "direction": "receivable", "party_id": party["id"],
        "description": "Factura por diseño", "amount": "1250.00", "currency": "PEN"
    }).json()
    cash = client.post("/cash-transactions", json={
        "direction": "receipt", "transaction_date": "2026-12-02",
        "amount": "1250.00", "currency": "PEN", "reference": "OP-889"
    }).json()
    assert receivable["status"] == "open"
    csv_bytes = (
        "fecha;descripcion;importe;moneda;referencia\n"
        "02/12/2026;Abono cliente;1250,00;PEN;OP-889\n"
    ).encode("utf-8")
    imported = client.post(
        f"/bank-statements/import-csv?bank_account_id={account.json()['id']}&created_by=Tesoreria",
        files={"file": ("estado.csv", csv_bytes, "text/csv")}
    )
    assert imported.status_code == 201
    statement_id = imported.json()["id"]
    assert imported.json()["line_count"] == 1
    detail = client.get(f"/bank-statements/{statement_id}/reconciliation").json()
    line_id = detail["lines"][0]["id"]
    assert detail["summary"]["pending"] == 1
    candidates = client.get(f"/bank-statement-lines/{line_id}/candidates")
    assert candidates.status_code == 200
    assert [x["id"] for x in candidates.json()] == [cash["id"]]

    matched = client.post(f"/bank-statement-lines/{line_id}/match", json={
        "cash_transaction_id": cash["id"], "matched_by": "Tesoreria",
        "match_note": "Abono conciliado con referencia bancaria"
    })
    assert matched.status_code == 201
    detail_after = client.get(f"/bank-statements/{statement_id}/reconciliation").json()
    assert detail_after["summary"]["reconciled"] == 1
    assert detail_after["summary"]["pending"] == 0

    second_match = client.post(f"/bank-statement-lines/{line_id}/match", json={
        "cash_transaction_id": cash["id"], "matched_by": "Tesoreria"
    })
    assert second_match.status_code == 409


def test_bank_reconciliation_rejects_currency_direction_and_duplicate_file(tmp_path):
    client = client_for(tmp_path)
    account = client.post("/bank-accounts", json={
        "bank_name": "Banco Demo", "account_label": "Cuenta USD", "currency": "USD"
    }).json()
    cash = client.post("/cash-transactions", json={
        "direction": "payment", "transaction_date": "2026-12-01",
        "amount": "500.00", "currency": "USD"
    }).json()
    csv_bytes = (
        "date,description,amount,currency,reference\n"
        "2026-12-02,Incoming test,500.00,USD,REF-1\n"
    ).encode("utf-8")
    args = f"/bank-statements/import-csv?bank_account_id={account['id']}"
    imported = client.post(args, files={"file": ("statement.csv", csv_bytes, "text/csv")})
    assert imported.status_code == 201
    line_id = client.get(f"/bank-statements/{imported.json()['id']}/reconciliation").json()["lines"][0]["id"]
    mismatch = client.post(f"/bank-statement-lines/{line_id}/match", json={
        "cash_transaction_id": cash["id"], "matched_by": "Admin"
    })
    assert mismatch.status_code == 422
    duplicate = client.post(args, files={"file": ("statement.csv", csv_bytes, "text/csv")})
    assert duplicate.status_code == 409

    wrong_currency = (
        "date,description,amount,currency\n"
        "2026-12-02,Cobro,100.00,PEN\n"
    ).encode("utf-8")
    rejected = client.post(args, files={"file": ("wrong.csv", wrong_currency, "text/csv")})
    assert rejected.status_code == 422
