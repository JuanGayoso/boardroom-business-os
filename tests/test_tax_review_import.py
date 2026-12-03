import json

from fastapi.testclient import TestClient

from boardroom_business_os.api import create_app


def review_package():
    return {
        "package_id": "BBOS-PE-TAX-2026-ACCOUNTANT-REVIEW-001",
        "schema_version": "1.0.0",
        "jurisdiction": "PE",
        "tax_year": 2026,
        "rules": [
            {
                "parameter_id": "PE-IGV-TOTAL-2026",
                "proposed_value": 0.18,
                "source": {"url": "https://example.invalid/igv-source"},
                "accountant_review": {
                    "decision": "approved",
                    "reviewer": "Contadora de prueba",
                    "review_date": "2026-12-02",
                    "comments": "Confirmado para el supuesto descrito.",
                    "corrected_value": None,
                    "corrected_applicability": "",
                    "replacement_source_url": ""
                }
            },
            {
                "parameter_id": "PE-SPOT-OTHER-BUSINESS-SERVICES-CIIU7421-2026",
                "proposed_value": 0.12,
                "source": {"url": "https://example.invalid/spot-source"},
                "accountant_review": {
                    "decision": "approved_with_changes",
                    "reviewer": "Contadora de prueba",
                    "review_date": "2026-12-02",
                    "comments": "Confirmar condiciones del contrato y umbral.",
                    "corrected_value": 0.12,
                    "corrected_applicability": "Aplicar únicamente si el servicio se encuentra efectivamente comprendido en CIIU 7421 y se cumplen los demás requisitos.",
                    "replacement_source_url": "https://orientacion.sunat.gob.pe/apendices-del-sistema-de-detracciones"
                }
            },
            {
                "parameter_id": "PE-UIT-2026",
                "proposed_value": 5500,
                "accountant_review": {
                    "decision": "pending",
                    "reviewer": "",
                    "review_date": "",
                    "comments": ""
                }
            }
        ]
    }


def test_accountant_feedback_import_preserves_comments_and_never_activates_rules(tmp_path):
    client = TestClient(create_app(tmp_path / "tax-review.sqlite3"))
    response = client.post("/tax-review/import", json={
        "imported_by": "Administrador",
        "package": review_package()
    })
    assert response.status_code == 201
    result = response.json()
    assert result["status"] == "partial_review"
    assert result["reviewed_items"] == 2
    assert result["pending_items"] == 1
    assert result["rules_activated"] is False

    detail = client.get(f"/tax-review/imports/{result['import_id']}")
    assert detail.status_code == 200
    data = detail.json()
    by_id = {item["parameter_id"]: item for item in data["items"]}
    assert by_id["PE-IGV-TOTAL-2026"]["decision"] == "approved"
    assert by_id["PE-SPOT-OTHER-BUSINESS-SERVICES-CIIU7421-2026"]["corrected_value"] == 0.12
    assert "contrato" in by_id["PE-SPOT-OTHER-BUSINESS-SERVICES-CIIU7421-2026"]["comments"]
    assert data["rules_activated"] is False

    # Feedback is stored as a review record, not automatically inserted into active rules.
    active = client.get("/tax/rules/active?rule_type=igv&on_date=2026-12-02")
    assert active.status_code == 200
    assert active.json() == []


def test_accountant_import_requires_reviewer_and_review_date(tmp_path):
    client = TestClient(create_app(tmp_path / "tax-review-validation.sqlite3"))
    package = review_package()
    package["rules"][0]["accountant_review"]["reviewer"] = ""
    response = client.post("/tax-review/import", json={
        "imported_by": "Administrador", "package": package
    })
    assert response.status_code == 422


def test_accountant_import_rejects_changes_without_corrected_value_or_conditions(tmp_path):
    client = TestClient(create_app(tmp_path / "tax-review-change-validation.sqlite3"))
    package = review_package()
    package["rules"][1]["accountant_review"]["corrected_value"] = None
    package["rules"][1]["accountant_review"]["corrected_applicability"] = ""
    response = client.post("/tax-review/import", json={
        "imported_by": "Administrador", "package": package
    })
    assert response.status_code == 422
