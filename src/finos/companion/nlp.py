"""Natural-language parsing for companion commands (reminders, expenses, habits).

Shared by every client (web, Telegram bot, Apple Watch dictation) through
``POST /companion/message``. Parsing is rule-based first so it is fast and
predictable offline; anything the rules can't classify is treated as a
question for the multi-agent graph.

    >>> parse("remind me to pay rent tomorrow at 9am", now=...)
    ParsedCommand(intent='reminder', text='pay rent', due_at=...)
    >>> parse("spent 450 on swiggy")
    ParsedCommand(intent='expense', amount=450.0, merchant='Swiggy', category='Food Delivery')
    >>> parse("did gym")
    ParsedCommand(intent='habit', habit='gym')
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

LOCAL_TZ = ZoneInfo(os.getenv("FINOS_TIMEZONE", "Asia/Kolkata"))

CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Food Delivery": ("swiggy", "zomato", "eatsure", "dominos", "domino's"),
    "Groceries": ("blinkit", "zepto", "bigbasket", "dmart", "grocer", "instamart", "vegetables"),
    "Transport": ("uber", "ola", "rapido", "metro", "petrol", "fuel", "cab", "auto", "irctc", "train", "flight"),
    "Dining": ("restaurant", "cafe", "coffee", "starbucks", "lunch", "dinner", "breakfast", "chai"),
    "Shopping": ("amazon", "flipkart", "myntra", "ajio", "nykaa", "croma", "shopping"),
    "Bills & Utilities": ("electricity", "rent", "wifi", "broadband", "recharge", "jio", "airtel", "gas", "water bill"),
    "Entertainment": ("netflix", "spotify", "prime", "hotstar", "movie", "bookmyshow", "pvr"),
    "Health": ("pharmacy", "medicine", "doctor", "apollo", "gym", "hospital"),
}

_NUM = r"(?:₹|rs\.?|inr)?\s*(?P<amount>\d[\d,]*(?:\.\d{1,2})?)\s*(?:₹|rs\.?|inr|rupees)?"
_WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
_MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}


@dataclass
class ParsedCommand:
    intent: str  # reminder | expense | habit | question
    text: str = ""
    due_at: datetime | None = None  # timezone-aware UTC
    amount: float | None = None
    merchant: str | None = None
    category: str | None = None
    habit: str | None = None


def categorize(merchant: str) -> str:
    m = merchant.lower()
    for category, keys in CATEGORY_KEYWORDS.items():
        if any(k in m for k in keys):
            return category
    return "Other"


# ------------------------------------------------------------------ time


def _parse_clock(s: str) -> time | None:
    m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", s.strip())
    if not m:
        return None
    hour, minute, ampm = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if ampm == "pm" and hour < 12:
        hour += 12
    if ampm == "am" and hour == 12:
        hour = 0
    if hour > 23 or minute > 59:
        return None
    return time(hour, minute)


def parse_when(phrase: str, now: datetime) -> datetime | None:
    """Resolve a time phrase relative to ``now`` (aware, local tz). Returns local aware datetime."""
    p = phrase.lower().strip()

    m = re.fullmatch(r"in\s+(\d+|an?|half an)\s*(min(?:ute)?s?|hours?|hrs?|days?|weeks?)", p)
    if m:
        qty_s, unit = m.group(1), m.group(2)
        qty = 0.5 if qty_s == "half an" else 1 if qty_s in ("a", "an") else int(qty_s)
        if unit.startswith("min"):
            return now + timedelta(minutes=qty)
        if unit.startswith(("hour", "hr")):
            return now + timedelta(hours=qty)
        if unit.startswith("day"):
            return now + timedelta(days=qty)
        return now + timedelta(weeks=qty)

    clock_part = None
    m = re.search(r"\bat\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)\s*$", p)
    if m:
        clock_part = _parse_clock(m.group(1))
        p = p[: m.start()].strip()
    elif re.fullmatch(r"\d{1,2}(?::\d{2})?\s*(?:am|pm)", p):
        clock_part, p = _parse_clock(p), ""

    named = {"morning": time(9, 0), "afternoon": time(14, 0), "evening": time(18, 0), "night": time(21, 0), "tonight": time(21, 0)}
    for word, t in named.items():
        if re.search(rf"\b{word}\b", p):
            clock_part = clock_part or t
            p = re.sub(rf"\b(this\s+)?{word}\b", "", p).strip()

    day = None
    if p in ("", "today"):
        day = now.date()
    elif p == "tomorrow":
        day = now.date() + timedelta(days=1)
    elif p == "day after tomorrow":
        day = now.date() + timedelta(days=2)
    else:
        wd = re.fullmatch(r"(?:on\s+|next\s+)?(" + "|".join(_WEEKDAYS) + r")", p)
        md = re.fullmatch(r"(?:on\s+)?(\d{1,2})(?:st|nd|rd|th)?\s+([a-z]{3})[a-z]*", p) or None
        dm = re.fullmatch(r"(?:on\s+)?([a-z]{3})[a-z]*\s+(\d{1,2})(?:st|nd|rd|th)?", p) or None
        if wd:
            delta = (_WEEKDAYS.index(wd.group(1)) - now.weekday()) % 7 or 7
            day = now.date() + timedelta(days=delta)
        elif md or dm:
            d, mon = (md.group(1), md.group(2)) if md else (dm.group(2), dm.group(1))
            if mon in _MONTHS:
                try:
                    day = now.date().replace(month=_MONTHS[mon], day=int(d))
                except ValueError:
                    return None
                if day < now.date():
                    day = day.replace(year=day.year + 1)
        else:
            return None

    if clock_part is None:
        clock_part = time(9, 0) if day != now.date() else None
        if clock_part is None:
            return None  # "today" with no time is too vague

    result = datetime.combine(day, clock_part, tzinfo=now.tzinfo)
    if result <= now and p in ("", "today"):
        result += timedelta(days=1)  # "at 9am" said at 10am means tomorrow
    return result


# --------------------------------------------------------------- commands

_REMINDER_RE = [
    # remind me to X <when>
    re.compile(r"^remind me (?:to |about )?(?P<text>.+?)\s+(?P<when>(?:in|at|on|tomorrow|today|tonight|next|this|day after)\b.*)$", re.I),
    # remind me <when> to X
    re.compile(r"^remind me\s+(?P<when>.+?)\s+to\s+(?P<text>.+)$", re.I),
]

_EXPENSE_RE = [
    re.compile(rf"^(?:spent|paid|log expense|expense)\s+{_NUM}\s+(?:on|for|at|to)?\s*(?P<merchant>.+)$", re.I),
    # short form: "uber 250" (at most 3 words before the amount)
    re.compile(rf"^(?P<merchant>[a-z][\w'.&-]*(?: [a-z][\w'.&-]*){{0,2}})\s+{_NUM}$", re.I),
]

_QUESTION_WORDS = {"what", "how", "why", "when", "where", "which", "who", "should", "can", "could", "is", "are", "do", "does", "will", "would", "show", "tell", "explain", "calculate", "compare"}

_HABIT_RE = re.compile(r"^(?:did|done|log habit|habit[: ]|completed|finished)\s*(?P<habit>[a-z][\w' -]{1,40})$", re.I)


def parse(message: str, now: datetime | None = None) -> ParsedCommand:
    now = (now or datetime.now(LOCAL_TZ)).astimezone(LOCAL_TZ)
    raw = message.strip()
    msg = re.sub(r"\s+", " ", raw).rstrip(".!")

    for rx in _REMINDER_RE:
        m = rx.match(msg)
        if m:
            when = parse_when(m.group("when"), now)
            if when:
                return ParsedCommand(intent="reminder", text=m.group("text").strip(), due_at=when.astimezone(ZoneInfo("UTC")))

    is_question = "?" in msg or msg.split(" ", 1)[0].lower() in _QUESTION_WORDS
    for rx in _EXPENSE_RE:
        m = None if is_question else rx.match(msg)
        if m:
            amount = float(m.group("amount").replace(",", ""))
            merchant = m.group("merchant").strip().title()
            if amount > 0 and merchant:
                return ParsedCommand(intent="expense", amount=amount, merchant=merchant, category=categorize(merchant), text=raw)

    m = _HABIT_RE.match(msg)
    if m:
        return ParsedCommand(intent="habit", habit=m.group("habit").strip().lower(), text=raw)

    return ParsedCommand(intent="question", text=raw)
