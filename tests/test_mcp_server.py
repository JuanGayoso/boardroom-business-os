from __future__ import annotations

import json

import pytest

from boardroom_business_os import mcp_server


def test_mcp_api_request_uses_localhost_and_filters_none_params(monkeypatch):
    captured = {}

    class FakeResponse:
        content = b'{"ok":true}'

        def raise_for_status(self):
            return None

        def json(self):
            return {"ok": True}

    class FakeClient:
        def __init__(self, timeout):
            captured["timeout"] = timeout

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def request(self, method, url, params=None, json=None):
            captured.update(method=method, url=url, params=params, payload=json)
            return FakeResponse()

    monkeypatch.setattr(mcp_server.httpx, "Client", FakeClient)
    result = mcp_server._api_request(
        "GET", "/opportunities", params={"status": "open", "unused": None}
    )

    assert result == {"ok": True}
    assert captured["url"] == "http://127.0.0.1:8000/opportunities"
    assert captured["params"] == {"status": "open"}


def test_mcp_api_request_rejects_non_local_api_url(monkeypatch):
    monkeypatch.setenv("BBOS_API_URL", "https://example.com")
    with pytest.raises(RuntimeError, match="localhost"):
        mcp_server._api_request("GET", "/health")


def test_mcp_project_draft_tools_only_create_proposed_records(monkeypatch):
    calls = []

    def fake_request(method, path, *, params=None, payload=None):
        calls.append((method, path, payload))
        return {"status": "proposed"}

    monkeypatch.setattr(mcp_server, "_api_request", fake_request)

    decision = mcp_server.boardroom_create_decision_draft(
        title="Evaluar propuesta",
        question="¿Aprobamos la propuesta?",
        owner="Dirección",
    )
    action = mcp_server.boardroom_create_action_draft(
        title="Preparar escenario",
        owner="PMO",
    )

    assert decision["status"] == "proposed"
    assert action["status"] == "proposed"
    assert [call[1] for call in calls] == ["/decisions", "/action-items"]
    assert all(call[0] == "POST" for call in calls)
