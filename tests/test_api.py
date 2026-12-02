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
