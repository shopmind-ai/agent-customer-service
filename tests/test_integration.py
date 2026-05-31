import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    from agent.validator import validator_node

    def fake_invoke(state):
        state = {**state, "intent": "chat", "final_answer": "您好！有什么可以帮您？"}
        state = validator_node(state)
        return state

    mock_graph = MagicMock()
    mock_graph.invoke.side_effect = fake_invoke

    with patch("utils.startup.check_and_init"), \
         patch("agent.memory.load_session", return_value=[]), \
         patch("agent.memory.save_session"):
        import importlib
        import main as m
        importlib.reload(m)
        m._graph = mock_graph
        yield TestClient(m.app)


def test_invoke_returns_answer_and_session_id(client):
    resp = client.post("/invoke", json={"message": "你好", "customer_id": "1"})
    assert resp.status_code == 200
    body = resp.json()
    assert "answer" in body
    assert "session_id" in body
    assert "intent" in body
    assert "usage" in body
    assert len(body["session_id"]) > 0


def test_invoke_reuses_session_id(client):
    resp = client.post("/invoke", json={
        "message": "退货政策？",
        "session_id": "fixed-session-123",
        "customer_id": "1"
    })
    assert resp.json()["session_id"] == "fixed-session-123"


def test_invoke_generates_session_id_when_none(client):
    resp1 = client.post("/invoke", json={"message": "你好", "customer_id": "1"})
    resp2 = client.post("/invoke", json={"message": "你好", "customer_id": "1"})
    assert resp1.json()["session_id"] != resp2.json()["session_id"]


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    assert resp.json()["service"] == "agent-customer-service"
