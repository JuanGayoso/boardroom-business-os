import csv
import json

from boardroom_business_os.cli import load_accountant_csv


def test_csv_round_trip_keeps_original_proposal_and_imports_accountant_feedback(tmp_path):
    baseline = {
        "package_id": "BBOS-PE-TAX-2026-ACCOUNTANT-REVIEW-TEST",
        "schema_version": "1.0.0",
        "jurisdiction": "PE",
        "tax_year": 2026,
        "company_profile_to_complete": {"ruc": "", "legal_tax_regime_2026": "unknown"},
        "package_review": {"decision": "pending", "overall_comments": ""},
        "rules": [
            {
                "parameter_id": "PE-IGV-2026",
                "proposed_value": 0.18,
                "source": {"url": "https://example.invalid/igv"},
                "accountant_review": {"decision": "pending", "corrected_value": None}
            },
            {
                "parameter_id": "PE-SPOT-2026",
                "proposed_value": 0.12,
                "source": {"url": "https://example.invalid/spot"},
                "accountant_review": {"decision": "pending", "corrected_value": None}
            }
        ]
    }
    baseline_path = tmp_path / "baseline.json"
    baseline_path.write_text(json.dumps(baseline), encoding="utf-8")
    csv_path = tmp_path / "reviewed.csv"
    csv_path.write_text(
        "parameter_id;accountant_decision;corrected_value;corrected_applicability;accountant_comments;accountant_name;review_date;replacement_source_url;company_ruc;company_tax_regime;package_accountant_name;package_review_date;package_overall_decision;package_overall_comments\n"
        "PE-IGV-2026;approved;;;;Contadora;2026-12-02;;20123456789;general;Contadora;2026-12-02;approved;Validado\n"
        "PE-SPOT-2026;approved_with_changes;0.11;Solo alcance específico;Revisar contrato;Contadora;2026-12-02;https://example.invalid/new-spot;20123456789;general;Contadora;2026-12-02;approved;Validado\n",
        encoding="utf-8"
    )

    result = load_accountant_csv(csv_path, baseline_path)
    assert result["company_profile_to_complete"]["ruc"] == "20123456789"
    assert result["company_profile_to_complete"]["legal_tax_regime_2026"] == "general"
    assert result["package_review"]["decision"] == "approved"
    rules = {r["parameter_id"]: r for r in result["rules"]}
    assert rules["PE-IGV-2026"]["proposed_value"] == 0.18
    assert rules["PE-IGV-2026"]["accountant_review"]["decision"] == "approved"
    assert rules["PE-SPOT-2026"]["proposed_value"] == 0.12
    assert rules["PE-SPOT-2026"]["accountant_review"]["corrected_value"] == 0.11
    assert rules["PE-SPOT-2026"]["accountant_review"]["comments"] == "Revisar contrato"


def test_csv_import_requires_all_baseline_parameter_ids(tmp_path):
    baseline = {
        "package_id": "BBOS-PE-TAX-2026-ACCOUNTANT-REVIEW-TEST",
        "schema_version": "1.0.0",
        "jurisdiction": "PE",
        "tax_year": 2026,
        "rules": [
            {"parameter_id": "PE-A", "proposed_value": 0.18, "source": {"url": "https://example.invalid/a"}}
        ]
    }
    baseline_path = tmp_path / "baseline.json"
    baseline_path.write_text(json.dumps(baseline), encoding="utf-8")
    csv_path = tmp_path / "reviewed.csv"
    csv_path.write_text("parameter_id;accountant_decision\nPE-UNKNOWN;pending\n", encoding="utf-8")

    try:
        load_accountant_csv(csv_path, baseline_path)
    except SystemExit as exc:
        assert "desconocido" in str(exc)
    else:
        raise AssertionError("Unknown parameter ID should be rejected")
