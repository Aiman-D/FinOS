"""Companion actions shared by the REST API, Telegram bot and Apple Watch client."""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime, timedelta

from sqlmodel import Session, col, select

from finos.agents.memory import store_memory
from finos.companion.nlp import LOCAL_TZ, ParsedCommand, categorize, parse
from finos.db.models import Habit, HabitLog, Reminder, Transaction

logger = logging.getLogger("finos.companion")


def _local_today() -> date:
    return datetime.now(LOCAL_TZ).date()


def as_utc(dt: datetime) -> datetime:
    """Normalise to aware UTC (SQLite hands datetimes back without tzinfo)."""
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


# ---------------------------------------------------------------- reminders


def create_reminder(session: Session, user_id: str, text: str, due_at: datetime, source: str = "api") -> Reminder:
    if due_at.tzinfo is None:
        due_at = due_at.replace(tzinfo=LOCAL_TZ)
    reminder = Reminder(user_id=user_id, text=text, due_at=due_at.astimezone(UTC), source=source)
    session.add(reminder)
    session.commit()
    session.refresh(reminder)
    return reminder


def list_reminders(session: Session, user_id: str, pending_only: bool = True) -> list[Reminder]:
    q = select(Reminder).where(Reminder.user_id == user_id)
    if pending_only:
        q = q.where(Reminder.delivered == False)  # noqa: E712
    return list(session.exec(q.order_by(col(Reminder.due_at))))


def due_reminders(session: Session, now: datetime | None = None) -> list[Reminder]:
    now_utc = as_utc(now or datetime.now(UTC))
    pending = session.exec(select(Reminder).where(Reminder.delivered == False))  # noqa: E712
    return [r for r in pending if as_utc(r.due_at) <= now_utc]


# ----------------------------------------------------------------- expenses


def log_expense(session: Session, user_id: str, amount: float, merchant: str, category: str | None = None, when: datetime | None = None) -> Transaction:
    txn = Transaction(
        user_id=user_id,
        date=as_utc(when or datetime.now(UTC)),
        merchant=merchant,
        category=category or categorize(merchant),
        amount=round(amount, 2),
    )
    session.add(txn)
    session.commit()
    session.refresh(txn)
    # make the new expense retrievable by the agents' RAG context
    store_memory(
        user_id,
        f"On {txn.date:%d %b %Y} spent ₹{txn.amount:,.2f} at {txn.merchant} [{txn.category}].",
        "financial_record",
        source_key=f"txn:{txn.id}",
    )
    return txn


def spend_between(session: Session, user_id: str, start: datetime, end: datetime) -> float:
    start, end = as_utc(start), as_utc(end)
    rows = session.exec(select(Transaction.date, Transaction.amount).where(Transaction.user_id == user_id))
    return round(sum(amount for when, amount in rows if start <= as_utc(when) < end), 2)


# ------------------------------------------------------------------- habits


def get_or_create_habit(session: Session, user_id: str, name: str) -> Habit:
    name = name.strip().lower()
    habit = session.exec(select(Habit).where(Habit.user_id == user_id, Habit.name == name)).first()
    if habit is None:
        habit = Habit(user_id=user_id, name=name)
        session.add(habit)
        session.commit()
        session.refresh(habit)
    return habit


def log_habit(session: Session, user_id: str, name: str, on: date | None = None) -> tuple[Habit, int]:
    """Mark a habit done for a day (idempotent). Returns the habit and its current streak."""
    habit = get_or_create_habit(session, user_id, name)
    day = on or _local_today()
    exists = session.exec(select(HabitLog).where(HabitLog.habit_id == habit.id, HabitLog.logged_on == day)).first()
    if exists is None:
        session.add(HabitLog(habit_id=habit.id, user_id=user_id, logged_on=day))
        session.commit()
    return habit, habit_streak(session, habit.id)


def habit_streak(session: Session, habit_id: int, today: date | None = None) -> int:
    """Consecutive days ending today (or yesterday, so an unlogged today doesn't break the streak)."""
    days = set(session.exec(select(HabitLog.logged_on).where(HabitLog.habit_id == habit_id)))
    cursor = today or _local_today()
    if cursor not in days:
        cursor -= timedelta(days=1)
    streak = 0
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def habit_overview(session: Session, user_id: str) -> list[dict]:
    today = _local_today()
    out = []
    for h in session.exec(select(Habit).where(Habit.user_id == user_id).order_by(col(Habit.name))):
        done_today = session.exec(select(HabitLog).where(HabitLog.habit_id == h.id, HabitLog.logged_on == today)).first() is not None
        out.append({"id": h.id, "name": h.name, "streak": habit_streak(session, h.id, today), "done_today": done_today})
    return out


# ------------------------------------------------------------------ summary


def daily_summary(session: Session, user_id: str) -> dict:
    now_local = datetime.now(LOCAL_TZ)
    start_local = now_local.replace(hour=0, minute=0, second=0, microsecond=0)
    month_local = start_local.replace(day=1)

    upcoming = [{"id": r.id, "text": r.text, "due_at": as_utc(r.due_at).isoformat()} for r in list_reminders(session, user_id)[:5]]
    until = now_local + timedelta(seconds=1)
    return {
        "date": start_local.date().isoformat(),
        "spent_today": spend_between(session, user_id, start_local, until),
        "spent_this_month": spend_between(session, user_id, month_local, until),
        "upcoming_reminders": upcoming,
        "habits": habit_overview(session, user_id),
    }


# ------------------------------------------------------------ message entry


def handle_command(session: Session, user_id: str, cmd: ParsedCommand, source: str) -> dict | None:
    """Execute a parsed non-question command. Returns None for questions (caller routes to agents)."""
    if cmd.intent == "reminder" and cmd.due_at:
        r = create_reminder(session, user_id, cmd.text, cmd.due_at, source)
        local = as_utc(r.due_at).astimezone(LOCAL_TZ)
        return {"intent": "reminder", "id": r.id, "reply": f"⏰ I'll remind you to {r.text} on {local:%a %d %b at %I:%M %p}."}

    if cmd.intent == "expense" and cmd.amount:
        t = log_expense(session, user_id, cmd.amount, cmd.merchant or "Unknown", cmd.category)
        return {"intent": "expense", "id": t.id, "reply": f"💸 Logged ₹{t.amount:,.2f} at {t.merchant} ({t.category})."}

    if cmd.intent == "habit" and cmd.habit:
        habit, streak = log_habit(session, user_id, cmd.habit)
        return {"intent": "habit", "id": habit.id, "reply": f"✅ {habit.name.title()} done. Streak: {streak} day{'s' if streak != 1 else ''}."}

    return None


__all__ = ["parse", "handle_command", "daily_summary", "due_reminders", "habit_overview", "log_expense", "log_habit", "create_reminder"]
