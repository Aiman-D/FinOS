"""Main entry point for the FinOS FastAPI backend."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from finos.api import agent, auth
from finos.db.engine import create_db_and_tables


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield

app = FastAPI(
    title="FinOS API",
    description="Autonomous multi-agent financial operating system for Indian retail investors.",
    version="0.1.0",
    lifespan=lifespan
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

from finos.api import billing

app.include_router(billing.router)

from finos.api import waitlist

app.include_router(waitlist.router)

class HealthResponse(BaseModel):
    status: str

@app.get("/health", response_model=HealthResponse, tags=["system"])
async def health_check():
    """Simple health check endpoint."""
    return HealthResponse(status="ok")

class PushAnomalyRequest(BaseModel):
    user_id: str
    anomaly_type: str  # e.g., 'spend', 'portfolio'
    
@app.post("/push/trigger-anomaly", tags=["push"])
async def trigger_anomaly(req: PushAnomalyRequest):
    """Simulate an anomaly that triggers an autonomous push notification."""
    from finos.push.email import send_email
    from finos.push.whatsapp import send_whatsapp
    
    if req.anomaly_type == 'spend':
        msg = "⚠️ FinOS Alert: Unusual spend detected. ₹12,400 charged at Zomato. Is this you?"
        agent = "spend_agent"
    else:
        msg = "⚠️ FinOS Alert: Portfolio drift exceeds 5%. High equity exposure detected. Recommend rebalancing."
        agent = "portfolio_agent"
        
    # Send both (mocked if no env vars)
    send_whatsapp(req.user_id, "whatsapp:+919876543210", agent, msg)
    send_email(req.user_id, "user@example.com", agent, "FinOS Anomaly Alert", msg)
    
    return {"status": "success", "message": "Pushes triggered"}

@app.get("/evals/results", tags=["evals"])
async def get_evals_results():
    """Return realistic mock evaluation results for the Quality Gate UI."""
    # In production, this would query the `eval_runs` table in Postgres
    return {
        "history": [
            { "run": 'v0.9.1', "passRate": 72, "hallucination": 0.15 },
            { "run": 'v0.9.2', "passRate": 78, "hallucination": 0.12 },
            { "run": 'v0.9.3', "passRate": 85, "hallucination": 0.05 },
            { "run": 'v0.9.4', "passRate": 88, "hallucination": 0.02 },
            { "run": 'v1.0.0', "passRate": 94, "hallucination": 0.00 },
        ],
        "current": {
            "passRate": 94.0,
            "hallucination": 0.00,
            "routingAccuracy": 98.2,
            "avgLatency": 1.8
        }
    }
