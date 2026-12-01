"""Local embedding model shared by document RAG and long-term memory.

Embeddings are produced by the same self-hosted Ollama server as chat
(`nomic-embed-text`, 768 dimensions), so neither documents nor financial
records are sent to a third-party API.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
EMBED_DIM = int(os.getenv("FINOS_EMBED_DIM", "768"))


@lru_cache(maxsize=1)
def get_embeddings() -> Any:
    """Return the embedding model (Ollama in production, deterministic fake in offline mode)."""
    from finos.agents.base import OLLAMA_BASE_URL, offline_mode

    if offline_mode():
        from langchain_core.embeddings import DeterministicFakeEmbedding

        return DeterministicFakeEmbedding(size=EMBED_DIM)

    from langchain_ollama import OllamaEmbeddings

    return OllamaEmbeddings(model=EMBED_MODEL, base_url=OLLAMA_BASE_URL)


def embed_query(text: str) -> list[float]:
    return get_embeddings().embed_query(text)


def embed_documents(texts: list[str]) -> list[list[float]]:
    return get_embeddings().embed_documents(texts)
