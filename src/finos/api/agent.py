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
    """Run the FinOS Supervisor agent with the given query.
    
    This is currently a skeleton stub. Later it will invoke LangGraph.
    """
    # TODO: Connect to Supervisor LangGraph and execute.
    return AgentRunResponse(
        user_id=current_user,
        query=request.query,
        answer="This is a stub answer from the FastAPI skeleton.",
        agents_fired=["supervisor"]
    )
