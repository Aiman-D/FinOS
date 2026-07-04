"""Agent routes for running FinOS sub-agents."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from finos.api.auth import get_current_user

router = APIRouter(prefix="/agent", tags=["agent"])

class AgentRunRequest(BaseModel):
    query: str = Field(..., description="The natural language query from the user")

class AgentRunResponse(BaseModel):
    user_id: str
    query: str
    answer: str
    agents_fired: list[str]

@router.post("/run", response_model=AgentRunResponse)
async def run_agent(
    request: AgentRunRequest,
    current_user: Annotated[str, Depends(get_current_user)]
):
    """Run the FinOS Supervisor agent with the given query."""
    from langchain_core.messages import HumanMessage

    from finos.agents.graph import build_graph
    from finos.agents.memory import retrieve_context
    
    # Retrieve user context from memory
    context_records = retrieve_context(current_user, request.query)
    memory_context = [r.content for r in context_records]
    
    graph = build_graph()
    
    state = {
        "user_id": current_user,
        "messages": [HumanMessage(content=request.query)],
        "memory_context": memory_context,
        "agents_fired": []
    }
    
    # Run the graph
    result = graph.invoke(state)
    
    # Extract the final answer and agents fired
    final_message = result["messages"][-1]
    agents_fired = result.get("agents_fired", [])
    
    return AgentRunResponse(
        user_id=current_user,
        query=request.query,
        answer=str(final_message.content),
        agents_fired=agents_fired
    )
