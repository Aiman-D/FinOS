"""Companion REST API: one surface for the Web, Telegram and Apple Watch clients.

``POST /companion/message`` accepts free text ("remind me to pay rent tomorrow at 9am",
"spent 450 on swiggy", "did gym", "can I afford a new phone?") and either executes the
command or answers it with the multi-agent graph.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field
from sqlmodel import Session

from finos.api.auth import get_current_user
from finos.companion import service
from finos.companion.nlp import parse
from finos.db.engine import get_session
from finos.db.models import Reminder

router = APIRouter(prefix="/companion", tags=["companion"])

CurrentUser = Annotated[str, Depends(get_current_user)]
DB = Annotated[Session, Depends(get_session)]
Source = Literal["web", "telegram", "watch", "api"]


class MessageIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    source: Source = "api"


class MessageOut(BaseModel):
    intent: str
    reply: str
    id: int | None = None
    agents_fired: list[str] = []


class ReminderIn(BaseModel):
    text: str
    due_at: datetime


class ExpenseIn(BaseModel):
    amount: float = Field(..., gt=0)
    merchant: str
    category: str | None = None


async def ask_agents(user_id: str, question: str) -> tuple[str, list[str]]:
    """Run the full context → supervisor → specialists graph and return the final answer."""
    import asyncio

    from finos.agents.graph import build_graph
    from finos.agents.memory import remember_turn

    graph = build_graph()
    result = await graph.ainvoke({"user_id": user_id, "messages": [HumanMessage(content=question)], "memory_context": [], "agents_fired": []})
    messages = result["messages"]
    answer = next((str(m.content) for m in reversed(messages) if getattr(m, "name", None) != "supervisor_routing" and m.content), "")
    await asyncio.to_thread(remember_turn, user_id, question, answer)
    return answer, sorted(set(result.get("agents_fired", [])))


@router.post("/message", response_model=MessageOut)
async def message(body: MessageIn, user: CurrentUser, session: DB):
    cmd = parse(body.text)
    done = service.handle_command(session, user, cmd, body.source)
    if done is not None:
        return MessageOut(**done)
    answer, fired = await ask_agents(user, body.text)
    return MessageOut(intent="question", reply=answer, agents_fired=fired)


@router.get("/summary")
async def summary(user: CurrentUser, session: DB):
    """Compact daily glance used by the watch app and the Telegram /today command."""
    return service.daily_summary(session, user)


@router.get("/reminders")
async def get_reminders(user: CurrentUser, session: DB, pending: bool = True):
    return [
        {"id": r.id, "text": r.text, "due_at": r.due_at.replace(tzinfo=UTC).isoformat(), "delivered": r.delivered, "source": r.source}
        for r in service.list_reminders(session, user, pending_only=pending)
    ]


@router.post("/reminders")
async def add_reminder(body: ReminderIn, user: CurrentUser, session: DB):
    r = service.create_reminder(session, user, body.text, body.due_at, "api")
    return {"id": r.id, "text": r.text, "due_at": r.due_at.replace(tzinfo=UTC).isoformat()}


@router.delete("/reminders/{reminder_id}")
async def delete_reminder(reminder_id: int, user: CurrentUser, session: DB):
    r = session.get(Reminder, reminder_id)
    if r is None or r.user_id != user:
        raise HTTPException(status_code=404, detail="Reminder not found")
    session.delete(r)
    session.commit()
    return {"deleted": reminder_id}


@router.post("/expenses")
async def add_expense(body: ExpenseIn, user: CurrentUser, session: DB):
    t = service.log_expense(session, user, body.amount, body.merchant, body.category)
    return {"id": t.id, "amount": t.amount, "merchant": t.merchant, "category": t.category, "date": t.date.isoformat()}


@router.get("/habits")
async def get_habits(user: CurrentUser, session: DB):
    return service.habit_overview(session, user)


@router.post("/habits/{name}/log")
async def log_habit(name: str, user: CurrentUser, session: DB):
    habit, streak = service.log_habit(session, user, name)
    return {"id": habit.id, "name": habit.name, "streak": streak}
