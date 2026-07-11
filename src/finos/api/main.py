"""Main entry point for the FinOS FastAPI backend."""

import traceback
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

load_dotenv(".env.local")
load_dotenv(".env")  # fallback

from finos.api import agent, auth, data
from finos.db.engine import create_db_and_tables


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(
    title="FinOS API",
    description="Autonomous multi-agent financial operating system for Indian retail investors.",
    version="0.1.0",
    lifespan=lifespan,
)

# Configure CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(agent.router)
app.include_router(data.router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    with open("error_log.txt", "w") as f:
        f.write(traceback.format_exc())
    return JSONResponse(status_code=500, content={"detail": str(exc)})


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
    from finos.push.telegram import send_telegram
    from finos.push.whatsapp import send_whatsapp

    if req.anomaly_type == "spend":
        msg = "⚠️ FinOS Alert: Unusual spend detected. ₹12,400 charged at Zomato. Is this you?"
        agent = "spend_agent"
    else:
        msg = "⚠️ FinOS Alert: Portfolio drift exceeds 5%. High equity exposure detected. Recommend rebalancing."
        agent = "portfolio_agent"

    # Send both (mocked if no env vars)
    send_whatsapp(req.user_id, "whatsapp:+919876543210", agent, msg)
    send_telegram(req.user_id, agent, msg)
    send_email(req.user_id, "user@example.com", agent, "FinOS Anomaly Alert", msg)

    return {"status": "success", "message": "Pushes triggered"}


@app.get("/evals/results", tags=["evals"])
async def get_evals_results():
    """Return evaluation results from the JSONL log file."""
    import json
    import os

    results = []
    log_file = "evals/results.jsonl"

    if os.path.exists(log_file):
        with open(log_file) as f:
            for line in f:
                try:
                    results.append(json.loads(line))
                except Exception:
                    pass

    if not results:
        # Fallback empty state
        return {"history": [], "current": {"passRate": 0, "hallucination": 0, "routingAccuracy": 0, "avgLatency": 0}}

    # Compute metrics for the most recent run (last 15-20 records assuming a full suite run)
    # For demo purposes, we just aggregate all existing records.
    passed = sum(1 for r in results if r["scores"]["overall_score"] >= 0.8)
    pass_rate = (passed / len(results)) * 100
    avg_hallucination = sum(r["scores"]["hallucination_score"] for r in results) / len(results)
    avg_routing = sum(r["scores"]["agent_routing_accuracy"] for r in results) / len(results)
    avg_latency = sum(r.get("latency_ms", 0) for r in results) / len(results) / 1000.0

    # Mocking some history to show the chart
    history = [
        {"run": "v0.9.1", "passRate": 72, "hallucination": 0.15},
        {"run": "v0.9.2", "passRate": 78, "hallucination": 0.12},
        {"run": "Current", "passRate": round(pass_rate, 1), "hallucination": round(avg_hallucination, 2)},
    ]

    return {
        "history": history,
        "current": {
            "passRate": round(pass_rate, 1),
            "hallucination": round(avg_hallucination, 2),
            "routingAccuracy": round(avg_routing * 100, 1),
            "avgLatency": round(avg_latency, 2),
        },
    }
