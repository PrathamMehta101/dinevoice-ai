from fastapi.testclient import TestClient

from app.agent.graph import run_agent_turn
from app.main import app

client = TestClient(app)


def test_agent_opening_hours_and_menu():
    res1 = run_agent_turn("What are your opening hours on Monday?", conversation_id="test-agent-1")
    assert res1["error"] is None
    assert "11" in res1["reply"] or "23" in res1["reply"] or "11:00" in res1["reply"]

    res2 = run_agent_turn("How much does Paneer Tikka cost?", conversation_id="test-agent-1")
    assert res2["error"] is None
    assert "320" in res2["reply"]


def test_chat_endpoint():
    response = client.post("/chat", json={"message": "Where is The Kitchen located?"})
    assert response.status_code == 200
    data = response.json()
    assert data["error"] is None
    assert "Mumbai" in data["reply"]
    assert data["conversation_id"]
