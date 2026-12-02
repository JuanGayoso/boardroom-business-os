import json

from fastapi.testclient import TestClient

from boardroom_business_os.api import create_app


class FakeProvider:
    name = "fake"
    model = "test-model"

    def __init__(self, fail_agent=None):
        self.calls = []
        self.fail_agent = fail_agent

    async def complete(self, *, agent_id, system_prompt, user_prompt):
        self.calls.append(agent_id)
        if agent_id == self.fail_agent:
            raise RuntimeError("synthetic failure")
        return f"Informe de prueba de {agent_id}"


def test_weekly_company_review_runs_executives_then_ceo(tmp_path):
    app = create_app(tmp_path / "agents.sqlite3")
    provider = FakeProvider()
    app.state.model_provider = provider
    client = TestClient(app)

    agents = client.get("/agents")
    assert agents.status_code == 200
    assert {"ceo", "cfo", "coo", "cmo", "pmo", "clo", "cto"}.issubset(
        {x["id"] for x in agents.json()}
    )

    response = client.post("/agent-workflows/weekly-company-review", json={
        "question": "¿Qué requiere atención esta semana?",
        "data_cutoff": "2026-12-02"
    })
    assert response.status_code == 201
    result = response.json()
    assert result["status"] == "completed"
    assert result["weekly_review"] == "Informe de prueba de ceo"
    assert provider.calls.count("ceo") == 1
    assert len(provider.calls) == 7
    detail = client.get(f"/agent-runs/{result['run_id']}").json()
    assert detail["status"] == "completed"
    assert len(detail["tasks"]) == 7


def test_failed_executive_prevents_false_ceo_synthesis(tmp_path):
    app = create_app(tmp_path / "agents-fail.sqlite3")
    provider = FakeProvider(fail_agent="cmo")
    app.state.model_provider = provider
    client = TestClient(app)

    response = client.post("/agent-workflows/weekly-company-review", json={
        "question": "Revisión semanal", "data_cutoff": "2026-12-02"
    })
    assert response.status_code == 201
    result = response.json()
    assert result["status"] == "partial"
    assert result["weekly_review"] is None
    assert "cmo" in result["failed_agents"]
    assert "ceo" not in provider.calls


def test_failed_ceo_synthesis_is_not_reported_as_completed(tmp_path):
    app = create_app(tmp_path / "agents-ceo-fail.sqlite3")
    provider = FakeProvider(fail_agent="ceo")
    app.state.model_provider = provider
    client = TestClient(app)

    response = client.post("/agent-workflows/weekly-company-review", json={
        "question": "Revisión semanal", "data_cutoff": "2026-12-02"
    })
    assert response.status_code == 201
    result = response.json()
    assert result["status"] == "partial"
    assert result["weekly_review"] is None
    assert "ceo" in result["failed_agents"]
