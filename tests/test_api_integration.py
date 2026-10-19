from fastapi.testclient import TestClient

from finos.api.main import app
from finos.db.engine import create_db_and_tables

create_db_and_tables()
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

    # Clean up dependency overrides
    app.dependency_overrides.clear()


def test_request_id_middleware():
    """Verify that X-Request-ID is generated or forwarded."""
    res = client.get("/health")
    assert res.status_code == 200
    assert "x-request-id" in res.headers
    assert len(res.headers["x-request-id"]) > 0

    custom_id = "finos-req-12345"
    res2 = client.get("/health", headers={"X-Request-ID": custom_id})
    assert res2.headers["x-request-id"] == custom_id


def test_metrics_endpoint():
    """Verify Prometheus metrics exposition."""
    res = client.get("/metrics")
    assert res.status_code == 200
    assert "text/plain" in res.headers["content-type"]
    body = res.text
    assert "finos_http_requests_total" in body
    assert "finos_eval_pass_rate" in body
    assert "finos_system_info" in body


def test_push_anomaly_auth():
    """Verify push anomaly simulation requires authentication."""
    # Unauthorized
    res = client.post("/push/trigger-anomaly", json={"user_id": "test_user", "anomaly_type": "spend"})
    assert res.status_code == 401

    # Authorized
    from finos.api.auth import get_current_user

    app.dependency_overrides[get_current_user] = lambda: "test@user.com"
    try:
        res = client.post(
            "/push/trigger-anomaly",
            json={"user_id": "test_user", "anomaly_type": "spend"},
            headers={"Authorization": "Bearer mocked_token"},
        )
        assert res.status_code == 200
        assert res.json()["status"] == "success"
    finally:
        app.dependency_overrides.clear()


def test_evals_results_auth():
    """Verify evals results endpoint requires authentication."""
    # Unauthorized
    res = client.get("/evals/results")
    assert res.status_code == 401

    # Authorized
    from finos.api.auth import get_current_user

    app.dependency_overrides[get_current_user] = lambda: "test@user.com"
    try:
        res = client.get("/evals/results", headers={"Authorization": "Bearer mocked_token"})
        assert res.status_code == 200
        data = res.json()
        assert "history" in data
        assert "current" in data
    finally:
        app.dependency_overrides.clear()


def test_passkey_challenge_ttl_and_replay():
    """Verify passkey challenges expire after 5 minutes and cannot be replayed."""
    from datetime import UTC, datetime, timedelta

    from finos.api.auth import _is_challenge_expired
    from finos.db.engine import get_session
    from finos.db.models import PasskeyChallenge

    # Check expiration calculation
    fresh_time = datetime.now(UTC) - timedelta(minutes=2)
    expired_time = datetime.now(UTC) - timedelta(minutes=6)
    assert not _is_challenge_expired(fresh_time)
    assert _is_challenge_expired(expired_time)

    # Invalidate / delete on verification attempt
    session = next(get_session())
    user_id = "test_passkey_user@finos.ai"
    # Seed a challenge
    challenge = PasskeyChallenge(
        user_id=user_id,
        challenge_b64="dGVzdF9jaGFsbGVuZ2U",
        created_at=datetime.now(UTC) - timedelta(minutes=10),
    )
    session.add(challenge)
    session.commit()

    # Attempt registration with expired challenge
    res = client.post(
        f"/auth/webauthn/verify-registration?user_id={user_id}",
        json={"id": "dummy_cred", "rawId": "dummy_cred", "response": {}},
    )
    assert res.status_code == 400
    assert "expired" in res.json()["detail"].lower()

    # Verify the record was deleted upon expiration (preventing reuse)
    assert session.get(PasskeyChallenge, user_id) is None


def test_agent_streaming_lifecycle_events(monkeypatch):
    """Verify that SSE stream yields agent_started, token chunks, and agent_completed."""
    from finos.api.auth import get_current_user

    app.dependency_overrides[get_current_user] = lambda: "test@user.com"

    class MockStreamGraph:
        async def astream_events(self, state, version):
            class MockChunk:
                content = "EMI calculation is ₹38,200."

            yield {"event": "on_chain_start", "name": "debt_agent", "data": {}}
            yield {"event": "on_chat_model_stream", "name": "debt_agent", "data": {"chunk": MockChunk()}}
            yield {"event": "on_chain_end", "name": "debt_agent", "data": {}}
            yield {"event": "on_chain_end", "name": "LangGraph", "data": {}}

    import finos.agents.graph as graph_module

    monkeypatch.setattr(graph_module, "build_graph", lambda: MockStreamGraph())

    try:
        headers = {"Authorization": "Bearer mocked_token"}
        res = client.post("/agent/run", json={"query": "Calculate my EMI"}, headers=headers)
        assert res.status_code == 200
        text = res.content.decode()

        assert '{"type": "agent_started", "agent": "debt_agent"}' in text
        assert '{"type": "token", "content": "EMI calculation is ₹38,200."}' in text
        assert '{"type": "agent_completed", "agent": "debt_agent"}' in text
        assert '{"type": "done", "agents_fired": ["debt_agent"]}' in text
    finally:
        app.dependency_overrides.clear()
