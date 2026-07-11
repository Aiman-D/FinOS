"""Knowledge Agent for RAG queries."""

import json

from langchain_core.messages import SystemMessage
from langchain_core.tools import tool

from finos.agents.base import AgentState, get_llm
from finos.tools import rag


@tool
def search_documents(query: str) -> str:
    """Search the user's uploaded documents or financial policy documents for an answer."""
    results = rag.query_documents(query, n_results=3)
    return json.dumps(results)


KNOWLEDGE_TOOLS = [search_documents]

knowledge_llm = get_llm().bind_tools(KNOWLEDGE_TOOLS)


def knowledge_node(state: AgentState) -> dict:
    """LangGraph node for the Knowledge Agent."""
    system_msg = SystemMessage(
        content=(
            "You are the FinOS Knowledge Agent. Your job is to answer questions based strictly on the user's uploaded documents, policies, or context. "
            "Always use the `search_documents` tool to find information before answering. "
            f"The current user's ID is {state.user_id}. "
            "If you cannot find the answer in the documents, state that clearly."
        )
    )

    context_msgs = []
    if state.memory_context:
        context_msgs = [SystemMessage(content=f"User Memory/Context:\n{'- ' + chr(10).join(state.memory_context)}")]

    messages = [system_msg] + context_msgs + state.messages
    response = knowledge_llm.invoke(messages)

    return {"messages": [response], "agents_fired": ["knowledge_agent"]}
