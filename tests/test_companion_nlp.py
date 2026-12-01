from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from finos.companion.nlp import categorize, parse

IST = ZoneInfo("Asia/Kolkata")
UTC = ZoneInfo("UTC")
NOW = datetime(2026, 12, 1, 10, 0, tzinfo=IST)  # a Tuesday


def local(cmd):
    return cmd.due_at.astimezone(IST)


@pytest.mark.parametrize(
    "text,expected_text,expected_local",
    [
        ("remind me to pay rent tomorrow at 9am", "pay rent", datetime(2026, 12, 2, 9, 0, tzinfo=IST)),
        ("Remind me to call Mom in 20 minutes", "call Mom", datetime(2026, 12, 1, 10, 20, tzinfo=IST)),
        ("remind me at 6pm to transfer SIP", "transfer SIP", datetime(2026, 12, 1, 18, 0, tzinfo=IST)),
        ("remind me to renew insurance on 5 dec", "renew insurance", datetime(2026, 12, 5, 9, 0, tzinfo=IST)),
        ("remind me to file ITR next friday", "file ITR", datetime(2026, 12, 4, 9, 0, tzinfo=IST)),
        ("remind me to check portfolio tonight", "check portfolio", datetime(2026, 12, 1, 21, 0, tzinfo=IST)),
        ("remind me to pay advance tax on 15 mar at 7:30pm", "pay advance tax", datetime(2027, 3, 15, 19, 30, tzinfo=IST)),
    ],
)
def test_reminders(text, expected_text, expected_local):
    cmd = parse(text, now=NOW)
    assert cmd.intent == "reminder"
    assert cmd.text == expected_text
    assert cmd.due_at.tzinfo is not None
    assert local(cmd) == expected_local


def test_past_clock_time_rolls_to_tomorrow():
    cmd = parse("remind me at 9am to stretch", now=NOW)
    assert local(cmd) == datetime(2026, 12, 2, 9, 0, tzinfo=IST)


def test_vague_reminder_falls_back_to_question():
    assert parse("remind me to do something sometime", now=NOW).intent == "question"


@pytest.mark.parametrize(
    "text,amount,merchant,category",
    [
        ("spent 450 on swiggy", 450.0, "Swiggy", "Food Delivery"),
        ("paid ₹1,200 for electricity", 1200.0, "Electricity", "Bills & Utilities"),
        ("uber 250", 250.0, "Uber", "Transport"),
        ("Spent Rs 99.50 at Starbucks", 99.5, "Starbucks", "Dining"),
    ],
)
def test_expenses(text, amount, merchant, category):
    cmd = parse(text, now=NOW)
    assert (cmd.intent, cmd.amount, cmd.merchant, cmd.category) == ("expense", amount, merchant, category)


@pytest.mark.parametrize("text", ["how much tax on 150000", "what is my emi 5000", "tax 80c deduction limit 150000", "Should I prepay 200000?"])
def test_questions_with_numbers_are_not_expenses(text):
    assert parse(text, now=NOW).intent == "question"


@pytest.mark.parametrize("text,habit", [("did gym", "gym"), ("Did Yoga.", "yoga"), ("log habit meditation", "meditation")])
def test_habits(text, habit):
    cmd = parse(text, now=NOW)
    assert cmd.intent == "habit" and cmd.habit == habit


def test_categorize_unknown_merchant():
    assert categorize("Local Tailor") == "Other"
