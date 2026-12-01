from datetime import UTC, date, datetime, timedelta

import pytest
from sqlmodel import Session, SQLModel, create_engine

import finos.db.models  # noqa: F401  (register tables)
from finos.companion import service
from finos.companion.nlp import parse


@pytest.fixture
def session(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite://")  # pgvector disabled -> memory writes are no-ops
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def test_habit_streak_counts_consecutive_days(session):
    today = date(2026, 12, 1)
    for d in (today - timedelta(days=2), today - timedelta(days=1), today):
        service.log_habit(session, "u", "Gym", on=d)
    habit = service.get_or_create_habit(session, "u", "gym")
    assert service.habit_streak(session, habit.id, today=today) == 3
    # logging twice on the same day is idempotent
    service.log_habit(session, "u", "gym", on=today)
    assert service.habit_streak(session, habit.id, today=today) == 3


def test_streak_survives_until_end_of_today(session):
    today = date(2026, 12, 1)
    service.log_habit(session, "u", "read", on=today - timedelta(days=1))
    habit = service.get_or_create_habit(session, "u", "read")
    assert service.habit_streak(session, habit.id, today=today) == 1
    assert service.habit_streak(session, habit.id, today=today + timedelta(days=1)) == 0


def test_due_reminders(session):
    now = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
    service.create_reminder(session, "u", "past", now - timedelta(minutes=1))
    service.create_reminder(session, "u", "future", now + timedelta(hours=1))
    assert [r.text for r in service.due_reminders(session, now)] == ["past"]


def test_handle_command_expense_and_question(session):
    out = service.handle_command(session, "u", parse("spent 450 on swiggy"), "telegram")
    assert out["intent"] == "expense" and "450" in out["reply"]
    assert service.handle_command(session, "u", parse("how is my portfolio?"), "telegram") is None


def test_daily_summary_shape(session):
    service.log_expense(session, "u", 120.0, "Chai Point")
    s = service.daily_summary(session, "u")
    assert set(s) == {"date", "spent_today", "spent_this_month", "upcoming_reminders", "habits"}
    assert s["spent_today"] == pytest.approx(120.0)
