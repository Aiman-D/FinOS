"""Main LangGraph construction for FinOS.

    context ─► supervisor ─┬─► portfolio_agent ⇄ portfolio_tools ─┐
                           ├─► debt_agent      ⇄ debt_tools      ─┤
                           ├─► tax_agent       ⇄ tax_tools       ─┼─► merger ─► END
                           ├─► goal_agent      ⇄ goal_tools      ─┤
                           ├─► spend_agent     ⇄ spend_tools     ─┘
                           ├─► knowledge_responder ─► END
                           └─► END (direct answer)
"""

import json

from langchain_core.messages import ToolMessage
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

from finos.agents.base import AgentState
from finos.agents.context import context_node, grounded_answer_node
from finos.agents.debt_agent import DEBT_TOOLS, debt_node
from finos.agents.goal_agent import GOAL_TOOLS, goal_node
from finos.agents.portfolio_agent import PORTFOLIO_TOOLS, portfolio_node
from finos.agents.spend_agent import SPEND_TOOLS, spend_node
from finos.agents.supervisor import SUB_AGENTS, merger_node, supervisor_node
from finos.agents.tax_agent import TAX_TOOLS, tax_node

AGENT_SPECS = {
    "portfolio": (portfolio_node, PORTFOLIO_TOOLS),
    "debt": (debt_node, DEBT_TOOLS),
    "tax": (tax_node, TAX_TOOLS),
    "goal": (goal_node, GOAL_TOOLS),
    "spend": (spend_node, SPEND_TOOLS),
}
assert list(AGENT_SPECS) == SUB_AGENTS


class StringifiedToolNode(ToolNode):
    """ToolNode that JSON-encodes non-string tool results so every LLM backend accepts them."""

    @staticmethod
    def _stringify(res):
        for msg in res.get("messages", []):
            if isinstance(msg, ToolMessage) and not isinstance(msg.content, str):
                msg.content = json.dumps(msg.content, default=str)
        return res

    def invoke(self, input, config=None, **kwargs):
        return self._stringify(super().invoke(input, config, **kwargs))

    async def ainvoke(self, input, config=None, **kwargs):
        return self._stringify(await super().ainvoke(input, config, **kwargs))


def _routing_decision(state: AgentState) -> list[str] | None:
    for msg in reversed(state.messages):
        if getattr(msg, "name", None) == "supervisor_routing":
            try:
                return json.loads(str(msg.content)).get("route_to", [])
            except json.JSONDecodeError:
                return None
    return None


def should_route_to(state: AgentState) -> list[str]:
    """Conditional routing function after the supervisor node."""
    last_message = state.messages[-1]
    if getattr(last_message, "name", None) != "supervisor_routing":
        return ["__end__"]

    try:
        agents = json.loads(str(last_message.content)).get("route_to", [])
    except json.JSONDecodeError:
        return ["__end__"]

    if "knowledge_responder" in agents:
        return ["knowledge_responder"]

    routes = [f"{a}_agent" for a in SUB_AGENTS if a in agents]
    return routes or ["__end__"]


def route_after_agent(state: AgentState, tool_node_name: str) -> str:
    last_message = state.messages[-1]
    if getattr(last_message, "tool_calls", None):
        return tool_node_name

    decision = _routing_decision(state)
    if decision is not None and len(decision) <= 1:
        return "__end__"
    return "merger"


def build_graph():
    """Build and compile the FinOS multi-agent LangGraph."""
    workflow = StateGraph(AgentState)

    workflow.add_node("context", context_node)
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("knowledge_responder", grounded_answer_node)
    workflow.add_node("merger", merger_node)

    for name, (node, tools) in AGENT_SPECS.items():
        agent_node, tool_node = f"{name}_agent", f"{name}_tools"
        workflow.add_node(agent_node, node)
        workflow.add_node(tool_node, StringifiedToolNode(tools))
        workflow.add_conditional_edges(
            agent_node,
            lambda s, t=tool_node: route_after_agent(s, t),
            {tool_node: tool_node, "merger": "merger", "__end__": END},
        )
        workflow.add_edge(tool_node, agent_node)

    workflow.set_entry_point("context")
    workflow.add_edge("context", "supervisor")
    workflow.add_conditional_edges(
        "supervisor",
        should_route_to,
        {**{f"{a}_agent": f"{a}_agent" for a in SUB_AGENTS}, "knowledge_responder": "knowledge_responder", "__end__": END},
    )
    workflow.add_edge("knowledge_responder", END)
    workflow.add_edge("merger", END)

    return workflow.compile()
