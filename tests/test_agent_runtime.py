import json

from fastapi.testclient import TestClient

from boardroom_business_os.api import create_app


class FakeProvider:
    name = "fake"
    model = "test-model"

    def __init__(self, fail_agent=None):
        self.calls = []
        self.prompts = []
        self.fail_agent = fail_agent

    async def complete(self, *, agent_id, system_prompt, user_prompt):
        self.calls.append(agent_id)
        self.prompts.append((agent_id, user_prompt))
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


def test_only_approved_company_memory_is_sent_to_agents(tmp_path):
    app = create_app(tmp_path / "agents-memory.sqlite3")
    provider = FakeProvider()
    app.state.model_provider = provider
    client = TestClient(app)

    pending = client.post("/company-memory", json={
        "scope": "company",
        "memory_key": "pending-secret-context",
        "content": "Este dato todavía no debe entrar al contexto del agente.",
        "source_reference": "internal-test",
        "created_by": "Owner"
    }).json()
    approved = client.post("/company-memory", json={
        "scope": "company",
        "memory_key": "approved-company-fact",
        "content": "Icónica desarrolla proyectos de arquitectura y consultoría.",
        "source_reference": "company-profile",
        "created_by": "Owner"
    }).json()
    review = client.post(f"/company-memory/{approved['id']}/review", json={
        "reviewer": "Owner", "decision": "approved"
    })
    assert review.status_code == 200

    run = client.post("/agent-workflows/weekly-company-review", json={
        "question": "Revisión de contexto", "data_cutoff": "2026-12-02"
    })
    assert run.status_code == 201
    combined_prompts = "\n".join(prompt for _, prompt in provider.prompts)
    assert "Icónica desarrolla proyectos de arquitectura y consultoría." in combined_prompts
    assert "Este dato todavía no debe entrar al contexto del agente." not in combined_prompts


def test_on_demand_specialist_consultation_is_scoped_and_audited(tmp_path):
    app = create_app(tmp_path / "specialist.sqlite3")
    provider = FakeProvider()
    app.state.model_provider = provider
    client = TestClient(app)

    response = client.post("/agents/proposal-fee-estimator/consult", json={
        "question": "Evalúa qué información hace falta para estructurar honorarios de una propuesta.",
        "data_cutoff": "2026-12-02"
    })
    assert response.status_code == 201
    result = response.json()
    assert result["agent_id"] == "proposal-fee-estimator"
    assert result["status"] == "completed"
    assert result["read_only"] is True
    assert result["reports_to"] == "cmo"
    assert provider.calls == ["proposal-fee-estimator"]

    detail = client.get(f"/agent-runs/{result['run_id']}").json()
    assert detail["status"] == "completed"
    assert len(detail["tasks"]) == 1
    assert detail["tasks"][0]["agent_id"] == "proposal-fee-estimator"


def test_specialist_endpoint_rejects_executive_agent(tmp_path):
    app = create_app(tmp_path / "specialist-reject.sqlite3")
    app.state.model_provider = FakeProvider()
    client = TestClient(app)
    response = client.post("/agents/cfo/consult", json={
        "question": "Ejecuta la revisión financiera."
    })
    assert response.status_code == 400
