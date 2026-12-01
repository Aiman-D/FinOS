"""Long-term memory for FinOS, stored in PostgreSQL/pgvector.

Three kinds of rows live in ``user_memory``:

* conversational memory – each question/answer turn, so later questions can refer back
* explicit facts        – goals, preferences and decisions the user states
* financial records     – transactions, holdings, loans and goals rendered as text and
                          embedded, so retrieval can ground answers in the user's own data

Embeddings come from the local Ollama server; nothing leaves the deployment.
"""

from __future__ import annotations

import logging
from datetime import datetime

from pydantic import BaseModel, Field

from finos.db import vector_store
from finos.tools.embeddings import embed_documents, embed_query

logger = logging.getLogger("finos.memory")


class MemoryRecord(BaseModel):
    id: str | None = None
    user_id: str
    content: str
    memory_type: str = Field(description="e.g. 'conversation', 'goal', 'preference', 'decision', 'financial_record'")
    created_at: datetime | None = None
    last_accessed: datetime | None = None
    similarity_score: float | None = None


def store_memory(user_id: str, content: str, memory_type: str, source_key: str | None = None) -> bool:
    """Embed and persist one memory. Returns False (and logs) if pgvector is unavailable."""
    if not vector_store.pgvector_enabled():
        return False
    try:
        vector_store.upsert_memory(user_id, content, memory_type, embed_query(content), source_key)
        return True
    except Exception as exc:
        logger.warning("Failed to store memory for %s: %s", user_id, exc)
        return False


def retrieve_context(user_id: str, query: str, limit: int = 5) -> list[MemoryRecord]:
    """Top-k memories for ``user_id`` by cosine similarity to ``query``."""
    if not vector_store.pgvector_enabled():
        return []
    try:
        rows = vector_store.search_memory(user_id, embed_query(query), limit)
    except Exception as exc:
        logger.warning("Failed to retrieve memory for %s: %s", user_id, exc)
        return []

    return [
        MemoryRecord(
            id=str(r[0]),
            user_id=r[1],
            content=r[2],
            memory_type=r[3],
            created_at=r[4],
            last_accessed=r[5],
            similarity_score=float(r[6]),
        )
        for r in rows
    ]


def remember_turn(user_id: str, question: str, answer: str) -> bool:
    """Persist a completed Q/A turn as conversational memory."""
    answer = answer.strip()
    if not answer:
        return False
    return store_memory(user_id, f"User asked: {question}\nFinOS answered: {answer[:800]}", "conversation")


def _financial_record_texts(user_id: str) -> list[tuple[str, str]]:
    """Render the user's financial rows as (source_key, text) pairs for embedding."""
    from sqlmodel import Session, select

    from finos.db.engine import engine
    from finos.db.models import Goal, Holding, Loan, Transaction

    out: list[tuple[str, str]] = []
    with Session(engine) as s:
        for t in s.exec(select(Transaction).where(Transaction.user_id == user_id)):
            flag = " (flagged as anomalous)" if t.is_anomaly else ""
            recur = " recurring" if t.is_recurring else ""
            out.append((f"txn:{t.id}", f"On {t.date:%d %b %Y} spent ₹{t.amount:,.2f} at {t.merchant} [{t.category}]{recur}{flag}."))
        for h in s.exec(select(Holding).where(Holding.user_id == user_id)):
            out.append(
                (
                    f"holding:{h.id}",
                    f"Holds {h.quantity:g} {h.ticker} on {h.exchange}, avg cost ₹{h.avg_cost:,.2f}, "
                    f"current ₹{h.current_price:,.2f}, unrealised P&L ₹{h.unrealised_pnl:,.2f}.",
                )
            )
        for loan in s.exec(select(Loan).where(Loan.user_id == user_id)):
            out.append(
                (
                    f"loan:{loan.id}",
                    f"Loan from {loan.lender}: balance ₹{loan.balance:,.2f} at {loan.rate}% with EMI ₹{loan.emi:,.2f}, next due {loan.next_due:%d %b %Y}.",
                )
            )
        for g in s.exec(select(Goal).where(Goal.user_id == user_id)):
            out.append(
                (
                    f"goal:{g.id}",
                    f"Goal '{g.name}': ₹{g.current_amount:,.2f} saved of ₹{g.target_amount:,.2f}, target date {g.target_date:%b %Y}.",
                )
            )
    return out


def index_financial_records(user_id: str) -> int:
    """(Re)index a user's financial records into pgvector. Idempotent via source_key upserts."""
    if not vector_store.pgvector_enabled():
        return 0
    records = _financial_record_texts(user_id)
    if not records:
        return 0
    vectors = embed_documents([text for _, text in records])
    for (key, text), vec in zip(records, vectors, strict=True):
        vector_store.upsert_memory(user_id, text, "financial_record", vec, source_key=key)
    return len(records)
