-- FinOS Phase 1, Step 2: RDS PostgreSQL memory schema.
-- Requires the pgvector extension to be available on the target RDS instance.

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS vector;

CREATE SCHEMA IF NOT EXISTS finos_memory;

CREATE TABLE IF NOT EXISTS finos_memory.user_memory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    content TEXT NOT NULL,
    embedding vector(1536) NOT NULL,
    memory_type TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_accessed TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT user_memory_memory_type_check CHECK (
        memory_type IN ('goal', 'preference', 'decision', 'context')
    ),
    CONSTRAINT user_memory_content_not_blank CHECK (length(btrim(content)) > 0)
);

CREATE INDEX IF NOT EXISTS user_memory_user_id_idx
    ON finos_memory.user_memory (user_id);

CREATE INDEX IF NOT EXISTS user_memory_memory_type_idx
    ON finos_memory.user_memory (memory_type);

CREATE INDEX IF NOT EXISTS user_memory_last_accessed_idx
    ON finos_memory.user_memory (last_accessed DESC);

CREATE INDEX IF NOT EXISTS user_memory_embedding_hnsw_idx
    ON finos_memory.user_memory
    USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS finos_memory.schema_migrations (
    version TEXT PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    description TEXT NOT NULL
);

INSERT INTO finos_memory.schema_migrations (version, description)
VALUES ('0001_initial_memory', 'Create initial FinOS pgvector memory schema')
ON CONFLICT (version) DO NOTHING;
