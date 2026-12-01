-- FinOS pgvector schema (document RAG + long-term user memory).
-- Applied automatically by finos.db.vector_store.ensure_schema(); kept here for manual provisioning.
-- Embedding dimension 768 = nomic-embed-text via Ollama.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS document_chunks (
    id          BIGSERIAL PRIMARY KEY,
    source      TEXT NOT NULL,
    page        INT  NOT NULL DEFAULT 1,
    chunk_id    INT  NOT NULL,
    content     TEXT NOT NULL,
    embedding   vector(768) NOT NULL,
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
    embedding     vector(768) NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_accessed TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (user_id, source_key)
);
CREATE INDEX IF NOT EXISTS user_memory_user_idx ON user_memory (user_id);
CREATE INDEX IF NOT EXISTS user_memory_embedding_idx
    ON user_memory USING hnsw (embedding vector_cosine_ops);
