"""Database models for FinOS."""
from typing import Optional
from sqlmodel import Field, SQLModel
from datetime import datetime, timezone

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    webauthn_id: str = Field(index=True, unique=True)
    email: Optional[str] = None
    subscription_tier: str = Field(default="basic") # 'basic' or 'pro'
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ChatHistory(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    role: str # 'user' or 'ai'
    content: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class WaitlistLead(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
