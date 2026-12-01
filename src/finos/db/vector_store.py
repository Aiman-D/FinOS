"""PostgreSQL + pgvector storage for document chunks and long-term user memory.

Two tables share one embedding space (see finos.tools.embeddings):

* ``document_chunks`` – policy/statement documents ingested for RAG
* ``user_memory``     – per-user facts: preferences, goals, past decisions and
                        indexed financial records (transactions, holdings, loans)

All similarity search uses cosine distance (``<=>``) backed by an HNSW index.
"""

from __future__ import annotations

import logging
import os
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any

from finos.tools.embeddings import EMBED_DIM

logger = logging.getLogger("finos.vector_store")

SCHEMA_SQL = f"""
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS document_chunks (
    id          BIGSERIAL PRIMARY KEY,
    source      TEXT NOT NULL,
    page        INT  NOT NULL DEFAULT 1,
    chunk_id    INT  NOT NULL,
    content     TEXT NOT NULL,
    embedding   vector({EMBED_DIM}) NOT NULL,
    UNIQUE (source, page, chunk_id)
);
CREATE INDEX IF NOT EXISTS document_chunks_embedding_idx
    ON document_chunks USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS user_memory (
    id            BIGSERIAL PRIMARY KEY,
    user_id       TEXT NOT NULL,
    content       TEXT NOT NULL,
    memory_type   TEXT NOT NULL,
    source_key    TEXT,
    embedding     vector({EMBED_DIM}) NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_accessed TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (user_id, source_key)
);
CREATE INDEX IF NOT EXISTS user_memory_user_idx ON user_memory (user_id);
CREATE INDEX IF NOT EXISTS user_memory_embedding_idx
    ON user_memory USING hnsw (embedding vector_cosine_ops);
"""

_schema_ready = False


def pgvector_enabled() -> bool:
    """pgvector is only used when DATABASE_URL points at PostgreSQL."""
    url = os.getenv("DATABASE_URL", "")
    return url.startswith(("postgres://", "postgresql://"))


@contextmanager
def connection():
    """Yield a psycopg2 connection with the pgvector type adapter registered."""
    import psycopg2
    from pgvector.psycopg2 import register_vector

    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        ensure_schema(conn)
        register_vector(conn)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def ensure_schema(conn: Any) -> None:
    global _schema_ready
    if _schema_ready:
        return
    with conn.cursor() as cur:
        cur.execute(SCHEMA_SQL)
    conn.commit()
    _schema_ready = True


# ---------------------------------------------------------------- documents


def upsert_document_chunks(rows: list[dict[str, Any]], embeddings: list[list[float]]) -> int:
    import numpy as np

    with connection() as conn, conn.cursor() as cur:
        for row, emb in zip(rows, embeddings, strict=True):
            cur.execute(
                """
                INSERT INTO document_chunks (source, page, chunk_id, content, embedding)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (source, page, chunk_id)
                DO UPDATE SET content = EXCLUDED.content, embedding = EXCLUDED.embedding
                """,
                (row["source"], row["page"], row["chunk_id"], row["content"], np.array(emb)),
            )
    return len(rows)


def search_document_chunks(query_embedding: list[float], k: int) -> list[dict[str, Any]]:
    import numpy as np

    with connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT source, page, chunk_id, content, 1 - (embedding <=> %s) AS similarity
            FROM document_chunks
            ORDER BY embedding <=> %s
            LIMIT %s
            """,
            (np.array(query_embedding), np.array(query_embedding), k),
        )
        return [
            {"source": r[0], "page": r[1], "chunk_id": r[2], "content": r[3], "similarity": float(r[4])}
            for r in cur.fetchall()
        ]


# ------------------------------------------------------------------ memory


def upsert_memory(user_id: str, content: str, memory_type: str, embedding: list[float], source_key: str | None = None) -> None:
    """Insert a memory. When ``source_key`` is given the row is updated in place instead of duplicated."""
    import numpy as np

    now = datetime.now(UTC)
    with connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO user_memory (user_id, content, memory_type, source_key, embedding, created_at, last_accessed)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (user_id, source_key)
            DO UPDATE SET content = EXCLUDED.content, embedding = EXCLUDED.embedding, last_accessed = EXCLUDED.last_accessed
            """,
            (user_id, content, memory_type, source_key, np.array(embedding), now, now),
        )


def search_memory(user_id: str, query_embedding: list[float], k: int) -> list[tuple]:
    import numpy as np

    with connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, user_id, content, memory_type, created_at, last_accessed,
                   1 - (embedding <=> %s) AS similarity
            FROM user_memory
            WHERE user_id = %s
            ORDER BY embedding <=> %s
            LIMIT %s
            """,
            (np.array(query_embedding), user_id, np.array(query_embedding), k),
        )
        rows = cur.fetchall()
        if rows:
            cur.execute("UPDATE user_memory SET last_accessed = %s WHERE id = ANY(%s)", (datetime.now(UTC), [r[0] for r in rows]))
        return rows
