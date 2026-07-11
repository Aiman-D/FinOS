from fastapi.testclient import TestClient
from finos.api.main import app

client = TestClient(app)


def test_health_check():
    """Test the health endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


def test_agent_run_unauthorized():
    """Test that agent/run requires authentication."""
    response = client.post("/agent/run", json={"query": "Hello"})
    assert response.status_code == 401


def test_agent_run_authorized(monkeypatch):
    """Test the agent/run endpoint with authentication and mocked graph."""
    # Mock authentication using dependency_overrides
    from finos.api.auth import get_current_user

    app.dependency_overrides[get_current_user] = lambda: "test@user.com"

    # Mock the graph to prevent actual LLM calls

    class MockGraph:
        async def astream_events(self, state, version):
            class MockEvent:
                pass

            class MockChunk:
                content = "Test response"
                name = "test_agent"

            yield {"event": "on_chain_start", "name": "test_agent", "data": {}}
            yield {"event": "on_chain_end", "name": "LangGraph", "data": {"output": {"messages": [MockChunk()]}}}

    import finos.agents.graph as graph_module

    monkeypatch.setattr(graph_module, "build_graph", lambda: MockGraph())

    # We need to send a valid token header to pass FastAPI's OAuth2PasswordBearer
    headers = {"Authorization": "Bearer mocked_token"}
    response = client.post("/agent/run", json={"query": "What is my EMI?"}, headers=headers)

    assert response.status_code == 200
    # response is SSE, so content type is text/event-stream
    assert "text/event-stream" in response.headers.get("content-type", "")

    # Check that the SSE yields the mocked message
    content = response.content.decode()
    assert "data:" in content
    assert "Test response" in content
