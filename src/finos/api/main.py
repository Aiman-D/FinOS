"""Main entry point for the FinOS FastAPI backend."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from finos.api import agent, auth

app = FastAPI(
    title="FinOS API",
    description="Autonomous multi-agent financial operating system for Indian retail investors.",
    version="0.1.0"
)

# Configure CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(agent.router)

class HealthResponse(BaseModel):
    status: str

@app.get("/health", response_model=HealthResponse, tags=["system"])
async def health_check():
    """Simple health check endpoint."""
    return HealthResponse(status="ok")
