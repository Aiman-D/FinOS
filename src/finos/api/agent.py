"""Agent routes for running FinOS sub-agents."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from finos.api.auth import get_current_user

router = APIRouter(prefix="/agent", tags=["agent"])


class AgentRunRequest(BaseModel):
    query: str = Field(..., description="The natural language query from the user")
    target_agent: str | None = None
    autopilot_enabled: bool = False


@router.post("/run")
async def run_agent(request: AgentRunRequest, current_user: Annotated[str, Depends(get_current_user)]):
    """Run the FinOS Supervisor agent with the given query and stream the response."""
    import asyncio
    import json

    from fastapi.responses import StreamingResponse
    from langchain_core.messages import HumanMessage, SystemMessage

    from finos.agents.graph import build_graph
    from finos.agents.memory import remember_turn

    # Memory + document retrieval happens inside the graph (context node)
    graph = build_graph()

    messages = []
    if request.target_agent and request.target_agent != "supervisor":
        messages.append(
            SystemMessage(
                content=(
                    f"SYSTEM DIRECTIVE: The user explicitly selected the '{request.target_agent}' agent. "
                    f"You MUST route this query to {request.target_agent} directly."
                )
            )
        )
    messages.append(HumanMessage(content=request.query))

    from finos.api.metrics import metrics

    state = {
        "user_id": current_user,
        "messages": messages,
        "memory_context": [],
        "agents_fired": [],
        "autopilot_enabled": request.autopilot_enabled,
    }

    tracked_nodes = ("supervisor", "merger", "knowledge_responder")

    async def event_generator():
        agents_fired: set[str] = set()
        answer_parts: list[str] = []
        try:
            tokens_streamed = 0

            async for event in graph.astream_events(state, version="v1"):
                kind = event["event"]
                name = event["name"]

                if kind == "on_chain_start" and (name.endswith("_agent") or name in tracked_nodes):
                    if name != "supervisor":
                        agents_fired.add(name)
                        metrics.record_agent_invocation(name)
                    yield f"data: {json.dumps({'type': 'agent_started', 'agent': name})}\n\n"

                elif kind == "on_chain_end" and (name.endswith("_agent") or name in tracked_nodes):
                    yield f"data: {json.dumps({'type': 'agent_completed', 'agent': name})}\n\n"

                elif kind == "on_chat_model_stream":
                    chunk = event["data"].get("chunk")
                    if chunk and hasattr(chunk, "content") and chunk.content:
                        content_str = str(chunk.content)
                        # Suppress supervisor routing JSON string chunks from leaking to end user
                        if not content_str.strip().startswith('{"route_to"'):
                            tokens_streamed += 1
                            answer_parts.append(content_str)
                            yield f"data: {json.dumps({'type': 'token', 'content': content_str}, ensure_ascii=False)}\n\n"

                elif kind == "on_chain_end" and name == "LangGraph":
                    # Fallback for models or mock graphs that do not emit stream tokens
                    if tokens_streamed == 0:
                        output = event["data"].get("output", {})
                        last_msg = None
                        if isinstance(output, dict):
                            for key, val in output.items():
                                if isinstance(val, dict) and "messages" in val and len(val["messages"]) > 0:
                                    last_msg = val["messages"][-1]
                                elif key == "messages" and isinstance(val, list) and len(val) > 0:
                                    last_msg = val[-1]

                        if last_msg and getattr(last_msg, "name", None) != "supervisor_routing" and last_msg.content:
                            answer_parts.append(str(last_msg.content))
                            yield f"data: {json.dumps({'type': 'token', 'content': str(last_msg.content)}, ensure_ascii=False)}\n\n"

            yield f"data: {json.dumps({'type': 'done', 'agents_fired': list(agents_fired)})}\n\n"

            # Persist the turn to long-term pgvector memory (no-op without Postgres)
            await asyncio.to_thread(remember_turn, current_user, request.query, "".join(answer_parts))

        except Exception as e:
            error_message = str(e)
            if "Failed to call a function" in error_message or "failed_generation" in error_message:
                fallback_msg = (
                    "I encountered a minor internal error while trying to retrieve that data. Could you please try asking in a slightly different way?"
                )
                yield f"data: {json.dumps({'type': 'token', 'content': fallback_msg}, ensure_ascii=False)}\n\n"
                yield f"data: {json.dumps({'type': 'done', 'agents_fired': list(agents_fired)})}\n\n"
            else:
                yield f"data: {json.dumps({'type': 'error', 'content': error_message})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
