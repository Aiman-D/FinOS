"""Database models for FinOS."""

from datetime import UTC, date, datetime

from sqlmodel import Field, SQLModel


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    webauthn_id: str | None = Field(default=None, index=True, unique=True)
    email: str = Field(index=True, unique=True)
    password_hash: str = Field(default="")
    subscription_tier: str = Field(default="basic")  # 'basic' or 'pro'
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ChatHistory(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    role: str  # 'user' or 'ai'
    content: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Holding(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    ticker: str
    exchange: str
    quantity: float
    avg_cost: float
    current_price: float
    unrealised_pnl: float
    weight_pct: float | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class PasskeyCredential(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    credential_id_b64: str  # base64url-encoded
    public_key_b64: str  # base64url-encoded
    sign_count: int


class PasskeyChallenge(SQLModel, table=True):
    user_id: str = Field(primary_key=True)
    challenge_b64: str  # base64url-encoded
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Transaction(SQLModel, table=True):
    __tablename__ = "transactions"
    id: int | None = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    date: datetime
    merchant: str
    category: str
    amount: float
    is_recurring: bool = False
    is_anomaly: bool = False
    anomaly_score: float | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Loan(SQLModel, table=True):
    __tablename__ = "loans"
    id: int | None = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    lender: str
    balance: float
    emi: float
    rate: float
    next_due: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Goal(SQLModel, table=True):
    __tablename__ = "goals"
    id: int | None = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    name: str
    target_amount: float
    current_amount: float
    target_date: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Reminder(SQLModel, table=True):
    __tablename__ = "reminders"
    id: int | None = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    text: str
    due_at: datetime = Field(index=True)
    delivered: bool = Field(default=False, index=True)
    source: str = "api"  # web | telegram | watch | api
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Habit(SQLModel, table=True):
    __tablename__ = "habits"
    id: int | None = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    name: str = Field(index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class HabitLog(SQLModel, table=True):
    __tablename__ = "habit_logs"
    id: int | None = Field(default=None, primary_key=True)
    habit_id: int = Field(foreign_key="habits.id", index=True)
    user_id: str = Field(index=True)
    logged_on: date = Field(index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
