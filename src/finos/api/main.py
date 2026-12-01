import logging
import time
import uuid
from contextlib import asynccontextmanager
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from finos.api import agent, auth, companion, data
from finos.api.metrics import metrics
from finos.db.engine import create_db_and_tables

load_dotenv(".env.local")
load_dotenv(".env")  # fallback

logger = logging.getLogger("finos.api")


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


@app.middleware("http")
async def add_observability_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    start_time = time.perf_counter()

    response = await call_next(request)

    duration_sec = time.perf_counter() - start_time
    duration_ms = duration_sec * 1000.0

    response.headers["X-Request-ID"] = request_id
    metrics.record_request(request.method, request.url.path, response.status_code, duration_sec)

    logger.info(
        "http_request method=%s path=%s status=%s duration_ms=%.2f request_id=%s",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
        request_id,
    )
    return response


app.include_router(auth.router)
app.include_router(agent.router)
app.include_router(data.router)
app.include_router(companion.router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled server exception: %s", exc)
    return JSONResponse(status_code=500, content={"detail": str(exc)})


class HealthResponse(BaseModel):
    status: str


@app.get("/health", response_model=HealthResponse, tags=["system"])
async def health_check():
    """Simple health check endpoint."""
    return HealthResponse(status="ok")


@app.get("/metrics", tags=["system"])
async def get_metrics():
    """Prometheus-compatible operational metrics endpoint."""
    return Response(
        content=metrics.export_prometheus_text(),
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )


class PushAnomalyRequest(BaseModel):
    user_id: str
    anomaly_type: str  # e.g., 'spend', 'portfolio'


@app.post("/push/trigger-anomaly", tags=["push"])
async def trigger_anomaly(
    req: PushAnomalyRequest,
    current_user: Annotated[str, Depends(auth.get_current_user)],
):
    """Simulate an anomaly that triggers an autonomous push notification."""
    from finos.push.email import send_email
    from finos.push.telegram import send_telegram
    from finos.push.whatsapp import send_whatsapp

    if req.anomaly_type == "spend":
        msg = "⚠️ FinOS Alert: Unusual spend detected. ₹12,400 charged at Zomato. Is this you?"
        agent_name = "spend_agent"
    else:
        msg = "⚠️ FinOS Alert: Portfolio drift exceeds 5%. High equity exposure detected. Recommend rebalancing."
        agent_name = "portfolio_agent"

    metrics.record_agent_invocation(agent_name)

    # Send both (mocked if no env vars)
    send_whatsapp(req.user_id, "whatsapp:+919876543210", agent_name, msg)
    send_telegram(req.user_id, agent_name, msg)
    send_email(req.user_id, "user@example.com", agent_name, "FinOS Anomaly Alert", msg)

    return {"status": "success", "message": "Pushes triggered"}


@app.get("/evals/results", tags=["evals"])
async def get_evals_results(
    current_user: Annotated[str, Depends(auth.get_current_user)],
):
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

    # Group logged cases into runs by day; "current" is the most recent day
    by_day: dict[str, list[dict]] = {}
    for r in results:
        by_day.setdefault(str(r.get("ts", ""))[:10] or "unknown", []).append(r)

    def pass_rate_of(rows: list[dict]) -> float:
        return sum(1 for r in rows if r["scores"]["overall_score"] >= 0.75) / len(rows) * 100

    history = [
        {
            "run": day,
            "passRate": round(pass_rate_of(rows), 1),
            "hallucination": round(sum(r["scores"]["hallucination_score"] for r in rows) / len(rows), 2),
        }
        for day, rows in sorted(by_day.items())
    ][-10:]

    results = by_day[max(by_day)]
    pass_rate = pass_rate_of(results)
    avg_hallucination = sum(r["scores"]["hallucination_score"] for r in results) / len(results)
    avg_routing = sum(r["scores"]["agent_routing_accuracy"] for r in results) / len(results)
    avg_latency = sum(r.get("latency_ms", 0) for r in results) / len(results) / 1000.0

    metrics.set_eval_pass_rate(pass_rate / 100.0)

    return {
        "history": history,
        "current": {
            "passRate": round(pass_rate, 1),
            "hallucination": round(avg_hallucination, 2),
            "routingAccuracy": round(avg_routing * 100, 1),
            "avgLatency": round(avg_latency, 2),
        },
    }
