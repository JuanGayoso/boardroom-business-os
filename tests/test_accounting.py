from fastapi.testclient import TestClient

from boardroom_business_os.api import create_app


def client_for(tmp_path):
    return TestClient(create_app(tmp_path / "accounting.sqlite3"))


def create_account(client, code, name, account_class, is_postable=True):
    response = client.post("/accounts", json={
        "code": code, "name": name, "account_class": account_class,
        "pcge_version": "PCGE_Modificado_2019", "is_postable": is_postable
    })
    assert response.status_code == 201, response.text
    return response.json()


def draft_journal(client, debit_code, credit_code, amount="1000.00", date="2026-12-02"):
    return client.post("/journal-entries", json={
        "entry_date": date,
        "description": "Registro contable de prueba",
        "reference": "TEST-001",
        "created_by": "Auxiliar",
        "source_type": "manual",
        "lines": [
            {"account_code": debit_code, "description": "Debe", "debit_pen": amount, "credit_pen": "0"},
            {"account_code": credit_code, "description": "Haber", "debit_pen": "0", "credit_pen": amount}
        ]
    })


def test_journal_requires_existing_accounts_and_balanced_pen_lines(tmp_path):
    client = client_for(tmp_path)
    create_account(client, "1041", "Cuentas corrientes", "1")
    create_account(client, "7041", "Servicios de arquitectura", "7")

    unbalanced = client.post("/journal-entries", json={
        "entry_date": "2026-12-02", "description": "Asiento descuadrado",
        "created_by": "Auxiliar", "lines": [
            {"account_code": "1041", "debit_pen": "100", "credit_pen": "0"},
            {"account_code": "7041", "debit_pen": "0", "credit_pen": "99"}
        ]
    })
    assert unbalanced.status_code == 422

    missing = client.post("/journal-entries", json={
        "entry_date": "2026-12-02", "description": "Cuenta inexistente",
        "created_by": "Auxiliar", "lines": [
            {"account_code": "9999", "debit_pen": "100", "credit_pen": "0"},
            {"account_code": "7041", "debit_pen": "0", "credit_pen": "100"}
        ]
    })
    assert missing.status_code == 404


def test_journal_review_approval_posting_trial_balance_and_general_ledger(tmp_path):
    client = client_for(tmp_path)
    create_account(client, "1041", "Cuentas corrientes", "1")
    create_account(client, "7041", "Servicios de arquitectura", "7")

    draft = draft_journal(client, "1041", "7041")
    assert draft.status_code == 201, draft.text
    entry_id = draft.json()["id"]
    assert draft.json()["status"] == "draft"
    assert draft.json()["debit_total_pen"] == "1000.00"
    assert draft.json()["credit_total_pen"] == "1000.00"

    reviewed = client.post(f"/journal-entries/{entry_id}/review", json={"reviewer": "Revisor"})
    assert reviewed.status_code == 200
    same_person = client.post(f"/journal-entries/{entry_id}/approve", json={"approver": "Revisor"})
    assert same_person.status_code == 409

    approved = client.post(f"/journal-entries/{entry_id}/approve", json={"approver": "Contador"})
    assert approved.status_code == 200
    posted = client.post(f"/journal-entries/{entry_id}/post", json={"poster": "Director"})
    assert posted.status_code == 200
    assert posted.json()["status"] == "posted"
    assert posted.json()["entry_number"] == 1

    trial = client.get("/reports/trial-balance?on_date=2026-12-31").json()
    assert trial["balanced"] is True
    assert trial["total_debit_pen"] == "1000.00"
    assert trial["total_credit_pen"] == "1000.00"

    ledger = client.get("/reports/general-ledger/1041?from_date=2026-12-01&to_date=2026-12-31").json()
    assert len(ledger["movements"]) == 1
    assert ledger["closing_net_debit_pen"] == "1000.00"


def test_posted_journal_can_only_be_corrected_by_approved_reversal(tmp_path):
    client = client_for(tmp_path)
    create_account(client, "1041", "Cuentas corrientes", "1")
    create_account(client, "7041", "Servicios", "7")
    draft = draft_journal(client, "1041", "7041", amount="250.00").json()
    entry_id = draft["id"]
    client.post(f"/journal-entries/{entry_id}/review", json={"reviewer": "Revisor"})
    client.post(f"/journal-entries/{entry_id}/approve", json={"approver": "Contador"})
    client.post(f"/journal-entries/{entry_id}/post", json={"poster": "Director"})

    reversal = client.post(f"/journal-entries/{entry_id}/reverse", json={
        "entry_date": "2026-12-03",
        "description": "Reversión por corrección",
        "reference": "REV-001",
        "created_by": "Auxiliar"
    })
    assert reversal.status_code == 201, reversal.text
    reversal_id = reversal.json()["id"]
    assert reversal.json()["status"] == "draft"
    assert reversal.json()["lines"][0]["debit_pen"] == "0"
    assert reversal.json()["lines"][0]["credit_pen"] == "250.00"

    client.post(f"/journal-entries/{reversal_id}/review", json={"reviewer": "Revisor 2"})
    client.post(f"/journal-entries/{reversal_id}/approve", json={"approver": "Contador 2"})
    posted_reversal = client.post(f"/journal-entries/{reversal_id}/post", json={"poster": "Director 2"})
    assert posted_reversal.status_code == 200
    assert posted_reversal.json()["status"] == "posted"
    assert client.get(f"/journal-entries/{entry_id}").json()["status"] == "reversed"

    trial = client.get("/reports/trial-balance?on_date=2026-12-31").json()
    assert trial["balanced"] is True
    assert all(account["net_debit_pen"] in ("0", "0.00") and
               account["net_credit_pen"] in ("0", "0.00")
               for account in trial["accounts"])
    ledger = client.get("/reports/general-ledger/1041").json()
    assert ledger["closing_net_debit_pen"] == "0.00"
    assert ledger["closing_net_credit_pen"] == "0" or ledger["closing_net_credit_pen"] == "0.00"


def test_foreign_currency_journal_line_requires_original_amount_and_rate(tmp_path):
    client = client_for(tmp_path)
    create_account(client, "1041", "Banco", "1")
    create_account(client, "7041", "Servicios", "7")
    invalid = client.post("/journal-entries", json={
        "entry_date": "2026-12-02", "description": "USD without evidence",
        "created_by": "Auxiliar", "lines": [
            {"account_code": "1041", "debit_pen": "375", "credit_pen": "0", "original_currency": "USD"},
            {"account_code": "7041", "debit_pen": "0", "credit_pen": "375"}
        ]
    })
    assert invalid.status_code == 422
