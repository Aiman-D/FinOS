"""Main LangGraph construction for FinOS."""

import json

from langchain_core.messages import ToolMessage
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode


class StringifiedToolNode(ToolNode):
    def invoke(self, input, config=None, **kwargs):
        res = super().invoke(input, config, **kwargs)
        for msg in res.get("messages", []):
            if isinstance(msg, ToolMessage) and not isinstance(msg.content, str):
                msg.content = json.dumps(msg.content, default=str)
        return res

    async def ainvoke(self, input, config=None, **kwargs):
        res = await super().ainvoke(input, config, **kwargs)
        for msg in res.get("messages", []):
            if isinstance(msg, ToolMessage) and not isinstance(msg.content, str):
                msg.content = json.dumps(msg.content, default=str)
        return res


from finos.agents.base import AgentState
from finos.agents.data_scientist import DATA_SCIENTIST_TOOLS, data_scientist_node
from finos.agents.debt_agent import DEBT_TOOLS, debt_node
from finos.agents.goal_agent import GOAL_TOOLS, goal_node
from finos.agents.insurance_agent import INSURANCE_TOOLS, insurance_node
from finos.agents.knowledge_agent import KNOWLEDGE_TOOLS, knowledge_node
from finos.agents.portfolio_agent import PORTFOLIO_TOOLS, portfolio_node
from finos.agents.retirement_agent import RETIREMENT_TOOLS, retirement_node
from finos.agents.robo_advisor_agent import ROBO_TOOLS, robo_advisor_node
from finos.agents.spend_agent import SPEND_TOOLS, spend_node
from finos.agents.supervisor import merger_node, supervisor_node
from finos.agents.tax_agent import TAX_TOOLS, tax_node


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
        if "knowledge" in agents:
            routes.append("knowledge_agent")
        if "insurance" in agents:
            routes.append("insurance_agent")
        if "robo_advisor" in agents:
            routes.append("robo_advisor_agent")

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
    workflow.add_node("knowledge_agent", knowledge_node)
    workflow.add_node("insurance_agent", insurance_node)
    workflow.add_node("robo_advisor_agent", robo_advisor_node)

    # Add Tool Nodes
    workflow.add_node("portfolio_tools", StringifiedToolNode(PORTFOLIO_TOOLS))
    workflow.add_node("debt_tools", StringifiedToolNode(DEBT_TOOLS))
    workflow.add_node("tax_tools", StringifiedToolNode(TAX_TOOLS))
    workflow.add_node("goal_tools", StringifiedToolNode(GOAL_TOOLS))
    workflow.add_node("spend_tools", StringifiedToolNode(SPEND_TOOLS))
    workflow.add_node("retirement_tools", StringifiedToolNode(RETIREMENT_TOOLS))
    workflow.add_node("data_scientist_tools", StringifiedToolNode(DATA_SCIENTIST_TOOLS))
    workflow.add_node("knowledge_tools", StringifiedToolNode(KNOWLEDGE_TOOLS))
    workflow.add_node("insurance_tools", StringifiedToolNode(INSURANCE_TOOLS))
    workflow.add_node("robo_tools", StringifiedToolNode(ROBO_TOOLS))

    # Add Merger Node
    workflow.add_node("merger", merger_node)

    # Tool conditional edges
    def route_tools(state: AgentState, tool_node_name: str) -> str:
        last_message = state.messages[-1]
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return tool_node_name

        # If only one agent was fired, we don't need to merge responses.
        for msg in reversed(state.messages):
            if getattr(msg, "name", None) == "supervisor_routing":
                try:
                    data = json.loads(str(msg.content))
                    if len(data.get("route_to", [])) <= 1:
                        return "__end__"
                except Exception:
                    pass
                break

        return "merger"

    workflow.add_conditional_edges(
        "portfolio_agent",
        lambda x: route_tools(x, "portfolio_tools"),
        {"portfolio_tools": "portfolio_tools", "merger": "merger", "__end__": END},
    )
    workflow.add_edge("portfolio_tools", "portfolio_agent")

    workflow.add_conditional_edges(
        "debt_agent",
        lambda x: route_tools(x, "debt_tools"),
        {"debt_tools": "debt_tools", "merger": "merger", "__end__": END},
    )
    workflow.add_edge("debt_tools", "debt_agent")

    workflow.add_conditional_edges(
        "tax_agent",
        lambda x: route_tools(x, "tax_tools"),
        {"tax_tools": "tax_tools", "merger": "merger", "__end__": END},
    )
    workflow.add_edge("tax_tools", "tax_agent")

    workflow.add_conditional_edges(
        "goal_agent",
        lambda x: route_tools(x, "goal_tools"),
        {"goal_tools": "goal_tools", "merger": "merger", "__end__": END},
    )
    workflow.add_edge("goal_tools", "goal_agent")

    workflow.add_conditional_edges(
        "spend_agent",
        lambda x: route_tools(x, "spend_tools"),
        {"spend_tools": "spend_tools", "merger": "merger", "__end__": END},
    )
    workflow.add_edge("spend_tools", "spend_agent")

    workflow.add_conditional_edges(
        "retirement_agent",
        lambda x: route_tools(x, "retirement_tools"),
        {"retirement_tools": "retirement_tools", "merger": "merger", "__end__": END},
    )
    workflow.add_edge("retirement_tools", "retirement_agent")

    workflow.add_conditional_edges(
        "data_scientist_agent",
        lambda x: route_tools(x, "data_scientist_tools"),
        {"data_scientist_tools": "data_scientist_tools", "merger": "merger", "__end__": END},
    )
    workflow.add_edge("data_scientist_tools", "data_scientist_agent")

    workflow.add_conditional_edges(
        "knowledge_agent",
        lambda x: route_tools(x, "knowledge_tools"),
        {"knowledge_tools": "knowledge_tools", "merger": "merger", "__end__": END},
    )
    workflow.add_edge("knowledge_tools", "knowledge_agent")

    workflow.add_conditional_edges(
        "insurance_agent",
        lambda x: route_tools(x, "insurance_tools"),
        {"insurance_tools": "insurance_tools", "merger": "merger", "__end__": END},
    )
    workflow.add_edge("insurance_tools", "insurance_agent")

    workflow.add_conditional_edges(
        "robo_advisor_agent",
        lambda x: route_tools(x, "robo_tools"),
        {"robo_tools": "robo_tools", "merger": "merger", "__end__": END},
    )
    workflow.add_edge("robo_tools", "robo_advisor_agent")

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
            "knowledge_agent": "knowledge_agent",
            "insurance_agent": "insurance_agent",
            "robo_advisor_agent": "robo_advisor_agent",
            "__end__": END,
        },
    )

    # Merger finishes the graph
    workflow.add_edge("merger", END)

    # Entry point
    workflow.set_entry_point("supervisor")

    return workflow.compile()
