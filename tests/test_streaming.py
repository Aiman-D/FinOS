"""Unit and integration tests for LangGraph streaming."""

import json

from langchain_core.messages import AIMessage

from finos.agents.base import AgentState
from finos.agents.graph import build_graph, should_route_to


def test_should_route_to_single_agent():
    state = AgentState(
        user_id="test_user",
        messages=[AIMessage(content=json.dumps({"route_to": ["portfolio"]}), name="supervisor_routing")],
    )
    routes = should_route_to(state)
    assert routes == ["portfolio_agent"]


def test_should_route_to_multiple_agents():
    state = AgentState(
        user_id="test_user",
        messages=[AIMessage(content=json.dumps({"route_to": ["portfolio", "debt", "tax"]}), name="supervisor_routing")],
    )
    routes = should_route_to(state)
    assert set(routes) == {"portfolio_agent", "debt_agent", "tax_agent"}


def test_should_route_to_end_on_direct_answer():
    state = AgentState(
        user_id="test_user",
        messages=[AIMessage(content="Hello! How can I help you today?")],
    )
    routes = should_route_to(state)
    assert routes == ["__end__"]


def test_graph_compilation():
    graph = build_graph()
    assert graph is not None
