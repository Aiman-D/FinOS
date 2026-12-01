import json

from langchain_core.messages import HumanMessage

from finos.agents.base import AgentState
from finos.agents.supervisor import supervisor_node


def test_supervisor_routing_portfolio(monkeypatch):
    """Test that the supervisor correctly routes portfolio questions to portfolio_agent."""

    # Mock the LLM to return a RouteResult
    import finos.agents.supervisor as supervisor_module
    from finos.agents.supervisor import RoutingDecision

    class MockLLM:
        def with_structured_output(self, schema):
            self.schema = schema
            return self

        def invoke(self, inputs):
            return RoutingDecision(agents=["portfolio_agent"], direct_answer=None)

    mock_llm = MockLLM()
    monkeypatch.setattr(supervisor_module, "supervisor_llm", mock_llm)

    state = AgentState(user_id="test_user", messages=[HumanMessage(content="What is my portfolio return?")], memory_context=[], agents_fired=[])

    result = supervisor_node(state)

    assert "messages" in result
    assert result["messages"][-1].name == "supervisor_routing"
    # "portfolio_agent" is normalised to the canonical sub-agent name
    assert json.loads(result["messages"][-1].content) == {"route_to": ["portfolio"]}


def test_supervisor_direct_answer(monkeypatch):
    """Test that the supervisor can answer directly for simple greetings."""

    import finos.agents.supervisor as supervisor_module
    from finos.agents.supervisor import RoutingDecision

    class MockLLM:
        def with_structured_output(self, schema):
            return self

        def invoke(self, inputs):
            return RoutingDecision(agents=[], direct_answer="Hello! How can I help you with your finances today?")

    mock_llm = MockLLM()
    monkeypatch.setattr(supervisor_module, "supervisor_llm", mock_llm)

    state = AgentState(user_id="test_user", messages=[HumanMessage(content="Hi there!")], memory_context=[], agents_fired=[])

    result = supervisor_node(state)

    assert "messages" in result
    assert result["messages"][-1].content == "Hello! How can I help you with your finances today?"


def _stub_supervisor(monkeypatch, decision):
    import finos.agents.supervisor as supervisor_module

    class MockLLM:
        def invoke(self, inputs):
            return decision

    monkeypatch.setattr(supervisor_module, "supervisor_llm", MockLLM())


def test_supervisor_drops_unknown_agents(monkeypatch):
    """Only the five specialists are routable; anything else is ignored."""
    from finos.agents.supervisor import RoutingDecision

    _stub_supervisor(monkeypatch, RoutingDecision(agents=["insurance", "tax", "debt", "tax"], direct_answer=None))
    state = AgentState(user_id="u", messages=[HumanMessage(content="Prepay or invest?")])
    result = supervisor_node(state)
    assert json.loads(result["messages"][-1].content) == {"route_to": ["tax", "debt"]}


def test_supervisor_sends_document_questions_to_knowledge_responder(monkeypatch):
    from finos.agents.supervisor import RoutingDecision

    _stub_supervisor(monkeypatch, RoutingDecision(agents=[], direct_answer=None))
    state = AgentState(user_id="u", messages=[HumanMessage(content="What is the withdrawal cooling period?")])
    result = supervisor_node(state)
    assert json.loads(result["messages"][-1].content) == {"route_to": ["knowledge_responder"]}
