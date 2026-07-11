"""Memory Agent for FinOS.

Manages storing and retrieving user preferences, goals, and context using pgvector on RDS.
"""

import os
from datetime import UTC, datetime

import psycopg2
from pgvector.psycopg2 import register_vector
from pydantic import BaseModel, Field


class MemoryRecord(BaseModel):
    id: str | None = None
    user_id: str
    content: str
    memory_type: str = Field(description="e.g. 'goal', 'preference', 'decision', 'context'")
    created_at: datetime | None = None
    last_accessed: datetime | None = None
    similarity_score: float | None = None


def get_pg_connection():
    """Get a connection to the RDS Postgres database."""
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        conn = psycopg2.connect(database_url)
    else:
        conn = psycopg2.connect(
            host=os.getenv("RDS_HOST", "localhost"),
            database=os.getenv("RDS_DB", "finos"),
            user=os.getenv("RDS_USER", "postgres"),
            password=os.getenv("RDS_PASSWORD", "postgres"),
            port=os.getenv("RDS_PORT", "5432"),
        )
    register_vector(conn)
    return conn


_embedding_model = None


def _get_embedding_model():
    global _embedding_model
    if _embedding_model is None:
        from sentence_transformers import SentenceTransformer

        # all-MiniLM-L6-v2 outputs 384 dimensions
        _embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedding_model


def _generate_embedding(text: str) -> list[float]:
    """Generate a vector embedding for the text.

    Uses sentence-transformers locally instead of a mocked vector.
    """
    model = _get_embedding_model()
    return model.encode(text).tolist()


def store_memory(user_id: str, content: str, memory_type: str) -> bool:
    """Store a new piece of memory for a user in the pgvector database."""
    embedding = _generate_embedding(content)

    try:
        with get_pg_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO user_memory (user_id, content, embedding, memory_type, created_at, last_accessed)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (user_id, content, embedding, memory_type, datetime.now(UTC), datetime.now(UTC)),
                )
            conn.commit()
        return True
    except Exception as exc:
        # Log the error in a real system
        print(f"Failed to store memory: {exc}")
        return False


def retrieve_context(user_id: str, query: str, limit: int = 5) -> list[MemoryRecord]:
    """Retrieve relevant memory context for a given query using pgvector similarity search."""
    query_embedding = _generate_embedding(query)

    try:
        with get_pg_connection() as conn:
            with conn.cursor() as cur:
                # <=> is cosine distance in pgvector. We sort by it ascending.
                cur.execute(
                    """
                    SELECT id, user_id, content, memory_type, created_at, last_accessed, 1 - (embedding <=> %s) AS similarity
                    FROM user_memory
                    WHERE user_id = %s
                    ORDER BY embedding <=> %s
                    LIMIT %s
                    """,
                    (query_embedding, user_id, query_embedding, limit),
                )

                records = cur.fetchall()

                # Update last_accessed for the retrieved records
                if records:
                    record_ids = [r[0] for r in records]
                    cur.execute(
                        """
                        UPDATE user_memory
                        SET last_accessed = %s
                        WHERE id = ANY(%s)
                        """,
                        (datetime.now(UTC), record_ids),
                    )
                conn.commit()

        memories = []
        for row in records:
            memories.append(
                MemoryRecord(
                    id=str(row[0]),
                    user_id=row[1],
                    content=row[2],
                    memory_type=row[3],
                    created_at=row[4],
                    last_accessed=row[5],
                    similarity_score=float(row[6]),
                )
            )
        return memories
    except Exception as exc:
        print(f"Failed to retrieve memory: {exc}")
        return []
