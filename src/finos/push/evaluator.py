"""Threshold Evaluator for Autonomous Agent Triggers."""

import json
from datetime import UTC, datetime

from langchain_core.messages import HumanMessage

# We import the graph directly to run the agent when a trigger hits
from finos.agents.graph import build_graph
from finos.push.telegram import send_telegram
from finos.push.whatsapp import send_whatsapp
from finos.tools.debt import credit_utilisation, get_emis
from finos.tools.portfolio import compute_drift
from finos.tools.spend import detect_anomaly
from finos.tools.tax import advance_tax_due


def evaluate_user(user_id: str):
    """Run nightly checks across all domains for a specific user.
    If a threshold is crossed, we trigger the agent to generate an alert.
    """
    alerts = []

    # 1. Evaluate Portfolio
    # Hardcoded target for MVP
    targets = {"HDFCBANK": 0.4, "RELIANCE": 0.4, "TCS": 0.2}
    drifts = compute_drift(user_id, targets)
    for drift in drifts:
        if abs(drift.drift_pct) > 5.0:
            alerts.append(
                {
                    "agent": "portfolio",
                    "trigger": "Allocation drift > 5%",
                    "details": f"{drift.ticker} is off target by {drift.drift_pct}%",
                }
            )
            break

    # 2. Evaluate Debt
    emis = get_emis(user_id)
    now = datetime.now(UTC)
    for emi in emis:
        days_until_due = (emi.next_due - now.date()).days
        if 0 <= days_until_due <= 3:
            alerts.append(
                {
                    "agent": "debt",
                    "trigger": "EMI due soon",
                    "details": f"EMI of ₹{emi.emi} for {emi.lender} due in {days_until_due} days",
                }
            )

    cu = credit_utilisation(user_id)
    if cu.utilisation_pct > 30.0:
        alerts.append(
            {
                "agent": "debt",
                "trigger": "High credit utilisation",
                "details": f"Utilisation is at {cu.utilisation_pct}% (>30%)",
            }
        )

    # 3. Evaluate Tax
    # Simplistic check for March advance tax (MVP logic)
    if now.month == 3 and now.day >= 8 and now.day <= 15:
        tax_due = advance_tax_due(user_id)
        if tax_due.amount_due > 0:
            alerts.append({"agent": "tax", "trigger": "Advance tax due", "details": f"₹{tax_due.amount_due} due by March 15"})

    # 4. Evaluate Spend
    anomalies = detect_anomaly(user_id)
    if anomalies:
        for anomaly in anomalies:
            alerts.append(
                {
                    "agent": "spend",
                    "trigger": "Unusual charge detected",
                    "details": f"₹{anomaly.amount} at {anomaly.merchant} is unusual",
                }
            )

    # 5. Route to LangGraph if any alerts fired
    if alerts:
        graph = build_graph()

        # We craft a system-level query that tells the supervisor what triggered
        query = (
            f"SYSTEM TRIGGER: The following thresholds were breached tonight: {json.dumps(alerts)}. "
            "Please generate the short, actionable push notifications for the user. Keep it under 160 characters."
        )

        state = {
            "user_id": user_id,
            "messages": [HumanMessage(content=query)],
            "memory_context": [],
            "agents_fired": [],
        }

        # Invoke agent
        result = graph.invoke(state)
        final_answer = result["messages"][-1].content

        # Here we would dispatch the final_answer to Whatsapp/Telegram/SNS
        send_whatsapp(user_id, "whatsapp:+919876543210", "evaluator", final_answer)
        send_telegram(user_id, "evaluator", final_answer)
        print(f"Generated alert for {user_id}: {final_answer}")
        return final_answer

    return None


def vercel_cron_handler(request=None):
    """Vercel Cron / Generic HTTP entry point for nightly evaluation."""
    from sqlmodel import select

    from finos.db.engine import get_session
    from finos.db.models import User

    try:
        session_gen = get_session()
        session = next(session_gen)
        users = session.exec(select(User)).all()
        for user in users:
            evaluate_user(str(user.email))  # assuming email is used as user_id in the system
    except Exception as e:
        print(f"Failed to evaluate users: {e}")
        return {"status": "error", "message": str(e)}

    return {"status": "success", "message": "Evaluation complete."}
