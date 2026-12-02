import io

from fastapi.testclient import TestClient
from pypdf import PdfWriter

from boardroom_business_os.api import create_app


def test_pdf_upload_persists_original_and_requires_manual_review(tmp_path):
    app = create_app(tmp_path / "uploads.sqlite3")
    client = TestClient(app)

    stream = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=300, height=300)
    writer.write(stream)
    pdf_bytes = stream.getvalue()

    response = client.post(
        "/document-imports?created_by=Finance",
        files={"file": ("factura-proveedor.pdf", pdf_bytes, "application/pdf")},
    )
    assert response.status_code == 201, response.text
    imported = response.json()
    assert imported["source_kind"] == "pdf"
    assert imported["import_state"] == "needs_review"
    assert imported["extracted"]["manual_fallback_required"] is True

    detail = client.get(f"/document-imports/{imported['id']}")
    assert detail.status_code == 200
    assert detail.json()["stored_original_available"] is True
    original = client.get(f"/document-imports/{imported['id']}/original")
    assert original.status_code == 200
    assert original.content == pdf_bytes

    approved = client.post(f"/document-imports/{imported['id']}/approve", json={
        "reviewer": "Contador",
        "document": {
            "issuer_tax_id": "20111111111",
            "receiver_tax_id": "20222222222",
            "document_type": "invoice",
            "series": "F001",
            "number": "888",
            "issue_date": "2026-12-01",
            "currency": "PEN",
            "total_amount": "1180.00",
            "taxable_base": "1000.00",
            "igv_amount": "180.00"
        }
    })
    assert approved.status_code == 201, approved.text
    assert approved.json()["source_file_sha256"] == imported["sha256"]
    assert client.get(f"/document-imports/{imported['id']}").json()["import_state"] == "approved"


def test_xml_upload_extracts_candidate_fields_and_deduplicates_source_bytes(tmp_path):
    app = create_app(tmp_path / "xml-uploads.sqlite3")
    client = TestClient(app)
    xml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2">
      <ID>F001-123</ID><IssueDate>2026-12-01</IssueDate>
      <DocumentCurrencyCode>PEN</DocumentCurrencyCode>
      <AccountingSupplierParty><Party><PartyTaxScheme><CompanyID>20111111111</CompanyID></PartyTaxScheme></Party></AccountingSupplierParty>
      <AccountingCustomerParty><Party><PartyTaxScheme><CompanyID>20222222222</CompanyID></PartyTaxScheme></Party></AccountingCustomerParty>
      <TaxTotal><TaxAmount currencyID="PEN">180.00</TaxAmount></TaxTotal>
      <LegalMonetaryTotal><TaxExclusiveAmount currencyID="PEN">1000.00</TaxExclusiveAmount><PayableAmount currencyID="PEN">1180.00</PayableAmount></LegalMonetaryTotal>
    </Invoice>"""
    upload = client.post(
        "/document-imports?created_by=Finance",
        files={"file": ("factura.xml", xml, "application/xml")},
    )
    assert upload.status_code == 201, upload.text
    result = upload.json()
    assert result["source_kind"] == "sunat_xml"
    assert result["extracted"]["issuer_tax_id"] == "20111111111"
    assert result["extracted"]["total_amount"] == "1180.00"
    assert result["approval_required"] is True

    duplicate = client.post(
        "/document-imports?created_by=Finance",
        files={"file": ("copia.xml", xml, "application/xml")},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"]["existing_import_id"] == result["id"]

    approved = client.post(f"/document-imports/{result['id']}/approve", json={
        "reviewer": "Contador",
        "document": {
            "issuer_tax_id": "20111111111",
            "receiver_tax_id": "20222222222",
            "document_type": "invoice",
            "series": "F001",
            "number": "123",
            "issue_date": "2026-12-01",
            "currency": "PEN",
            "total_amount": "1180.00",
            "taxable_base": "1000.00",
            "igv_amount": "180.00"
        }
    })
    assert approved.status_code == 201, approved.text
    assert approved.json()["import_state"] == "approved"
