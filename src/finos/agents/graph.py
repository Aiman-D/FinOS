"""Main LangGraph construction for FinOS."""

import json

from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

from finos.agents.base import AgentState
from finos.agents.debt_agent import DEBT_TOOLS, debt_node
from finos.agents.goal_agent import GOAL_TOOLS, goal_node
from finos.agents.portfolio_agent import PORTFOLIO_TOOLS, portfolio_node
from finos.agents.retirement_agent import RETIREMENT_TOOLS, retirement_node
from finos.agents.spend_agent import SPEND_TOOLS, spend_node
from finos.agents.supervisor import merger_node, supervisor_node
from finos.agents.tax_agent import TAX_TOOLS, tax_node
from finos.agents.data_scientist import DATA_SCIENTIST_TOOLS, data_scientist_node


def should_route_to(state: AgentState) -> list[str]:
    """Conditional routing function after the supervisor node."""
    last_message = state.messages[-1]

    # If supervisor didn't output the special routing JSON message, we're done (direct answer)
    if last_message.name != "supervisor_routing":
        return ["__end__"]

    try:
        data = json.loads(str(last_message.content))
        agents = data.get("route_to", [])

        # Map agent names to node names
        routes = []
        if "portfolio" in agents:
            routes.append("portfolio_agent")
        if "debt" in agents:
            routes.append("debt_agent")
        if "tax" in agents:
            routes.append("tax_agent")
        if "goal" in agents:
            routes.append("goal_agent")
        if "spend" in agents:
            routes.append("spend_agent")
        if "retirement" in agents:
            routes.append("retirement_agent")
        if "data_scientist" in agents:
            routes.append("data_scientist_agent")

        if not routes:
            return ["__end__"]

        return routes
    except json.JSONDecodeError:
        return ["__end__"]


def build_graph() -> StateGraph:
    """Build and return the FinOS multi-agent LangGraph."""
    workflow = StateGraph(AgentState)

    # Add Agent Nodes
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("portfolio_agent", portfolio_node)
    workflow.add_node("debt_agent", debt_node)
    workflow.add_node("tax_agent", tax_node)
    workflow.add_node("goal_agent", goal_node)
    workflow.add_node("spend_agent", spend_node)
    workflow.add_node("retirement_agent", retirement_node)
    workflow.add_node("data_scientist_agent", data_scientist_node)

    # Add Tool Nodes
    workflow.add_node("portfolio_tools", ToolNode(PORTFOLIO_TOOLS))
    workflow.add_node("debt_tools", ToolNode(DEBT_TOOLS))
    workflow.add_node("tax_tools", ToolNode(TAX_TOOLS))
    workflow.add_node("goal_tools", ToolNode(GOAL_TOOLS))
    workflow.add_node("spend_tools", ToolNode(SPEND_TOOLS))
    workflow.add_node("retirement_tools", ToolNode(RETIREMENT_TOOLS))
    workflow.add_node("data_scientist_tools", ToolNode(DATA_SCIENTIST_TOOLS))

    # Add Merger Node
    workflow.add_node("merger", merger_node)

    # Tool conditional edges
    def route_tools(state: AgentState, tool_node_name: str) -> str:
        last_message = state.messages[-1]
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return tool_node_name
        return "merger"

    workflow.add_conditional_edges(
        "portfolio_agent",
        lambda x: route_tools(x, "portfolio_tools"),
        {"portfolio_tools": "portfolio_tools", "merger": "merger"},
    )
    workflow.add_edge("portfolio_tools", "portfolio_agent")

    workflow.add_conditional_edges(
        "debt_agent", lambda x: route_tools(x, "debt_tools"), {"debt_tools": "debt_tools", "merger": "merger"}
    )
    workflow.add_edge("debt_tools", "debt_agent")

    workflow.add_conditional_edges(
        "tax_agent", lambda x: route_tools(x, "tax_tools"), {"tax_tools": "tax_tools", "merger": "merger"}
    )
    workflow.add_edge("tax_tools", "tax_agent")

    workflow.add_conditional_edges(
        "goal_agent", lambda x: route_tools(x, "goal_tools"), {"goal_tools": "goal_tools", "merger": "merger"}
    )
    workflow.add_edge("goal_tools", "goal_agent")

    workflow.add_conditional_edges(
        "spend_agent", lambda x: route_tools(x, "spend_tools"), {"spend_tools": "spend_tools", "merger": "merger"}
    )
    workflow.add_edge("spend_tools", "spend_agent")

    workflow.add_conditional_edges(
        "retirement_agent",
        lambda x: route_tools(x, "retirement_tools"),
        {"retirement_tools": "retirement_tools", "merger": "merger"},
    )
    workflow.add_edge("retirement_tools", "retirement_agent")

    workflow.add_conditional_edges(
        "data_scientist_agent",
        lambda x: route_tools(x, "data_scientist_tools"),
        {"data_scientist_tools": "data_scientist_tools", "merger": "merger"},
    )
    workflow.add_edge("data_scientist_tools", "data_scientist_agent")

    # Routing from supervisor
    workflow.add_conditional_edges(
        "supervisor",
        should_route_to,
        {
            "portfolio_agent": "portfolio_agent",
            "debt_agent": "debt_agent",
            "tax_agent": "tax_agent",
            "goal_agent": "goal_agent",
            "spend_agent": "spend_agent",
            "retirement_agent": "retirement_agent",
            "data_scientist_agent": "data_scientist_agent",
            "__end__": END,
        },
    )

    # Merger finishes the graph
    workflow.add_edge("merger", END)

    # Entry point
    workflow.set_entry_point("supervisor")

    return workflow.compile()
