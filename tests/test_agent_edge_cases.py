"""Edge case tests for FinOS agents."""

from unittest.mock import MagicMock, patch

from langchain_core.messages import HumanMessage

from finos.agents.base import AgentState
from finos.agents.debt_agent import debt_node
from finos.agents.goal_agent import goal_node


def test_debt_agent_loan_simulation():
    """Verify that debt agent invokes simulate_loan tool for hypothetical loan inquiry."""
    state = AgentState(
        user_id="demo@finos.ai",
        messages=[HumanMessage(content="What if I take a 10 Lakh car loan at 9% for 5 years?")],
        memory_context=[],
        agents_fired=[],
    )
    mock_response = MagicMock()
    mock_response.content = "For a 10 Lakh car loan at 9% for 5 years, your monthly EMI would be approximately ₹20,758."
    mock_response.tool_calls = [
        {
            "name": "simulate_loan",
            "args": {"principal": 1000000, "rate": 9.0, "tenure_months": 60},
            "id": "call_123",
        }
    ]

    with patch("finos.agents.debt_agent.debt_llm") as mock_llm:
        mock_llm.invoke.return_value = mock_response
        res = debt_node(state)
        assert "messages" in res
        msg = res["messages"][0]
        assert len(msg.tool_calls) == 1
        assert msg.tool_calls[0]["name"] == "simulate_loan"
        assert "debt_agent" in res["agents_fired"]


def test_goal_agent_savings_calculation():
    """Verify that goal agent processes home savings goal inquiries."""
    state = AgentState(
        user_id="demo@finos.ai",
        messages=[HumanMessage(content="I wanna buy a home worth 50 Lakhs in the next 5 years. How much do I need to save monthly?")],
        memory_context=[],
        agents_fired=[],
    )
    mock_response = MagicMock()
    mock_response.content = "To save 50 Lakhs in 5 years, assuming an 8% annual return, you need to save approx ₹68,000 monthly."
    mock_response.tool_calls = []

    with patch("finos.agents.goal_agent.goal_llm") as mock_llm:
        mock_llm.invoke.return_value = mock_response
        res = goal_node(state)
        assert "messages" in res
        assert "goal_agent" in res["agents_fired"]
