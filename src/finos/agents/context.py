"""Context retrieval node: the first step of every FinOS graph run.

Pulls two kinds of grounding into ``AgentState.memory_context`` before the
Supervisor routes the query:

1. long-term user memory from pgvector (past turns, stated goals, indexed financial records)
2. the most relevant policy/document chunks from hybrid BM25 + pgvector RAG
"""

from __future__ import annotations

import logging

from langchain_core.messages import HumanMessage, SystemMessage

from finos.agents.base import AgentState, format_context, get_llm
from finos.agents.memory import retrieve_context
from finos.tools import rag

logger = logging.getLogger("finos.context")

MEMORY_K = 5
DOCS_K = 3


def latest_user_query(state: AgentState) -> str:
    for m in reversed(state.messages):
        if isinstance(m, HumanMessage):
            return str(m.content)
    return ""


def context_node(state: AgentState) -> dict:
    query = latest_user_query(state)
    if not query:
        return {}

    context: list[str] = list(state.memory_context)

    for record in retrieve_context(state.user_id, query, limit=MEMORY_K):
        context.append(f"[memory:{record.memory_type}] {record.content}")

    try:
        for hit in rag.query_documents(query, n_results=DOCS_K):
            if hit["source"] != "SecurityGuardrail":
                context.append(f"{hit['citation']} {hit['content']}")
    except Exception as exc:
        logger.warning("Document retrieval failed: %s", exc)

    # de-duplicate while preserving order
    seen: set[str] = set()
    deduped = [c for c in context if not (c in seen or seen.add(c))]
    return {"memory_context": deduped}


def grounded_answer_node(state: AgentState) -> dict:
    """Answer knowledge/policy/recall questions strictly from retrieved context, with citations."""
    system = SystemMessage(
        content=(
            "You are the FinOS Knowledge Responder. Answer the user's question using ONLY the retrieved context below. "
            "Cite document chunks using their [source, Page, Chunk] tags. If the context does not contain the answer, say so plainly."
        )
    )
    ctx = [SystemMessage(content=format_context(state.memory_context))] if state.memory_context else []
    response = get_llm().invoke([system] + ctx + state.messages)
    return {"messages": [response], "agents_fired": ["knowledge_responder"]}
