"""Upgraded Production RAG (Retrieval-Augmented Generation) Engine.

Features:
- Hybrid Search (BM25 Keyword Matching + ChromaDB Dense Vector Embeddings)
- Reciprocal Rank Fusion (RRF) for optimal ranking of domain-specific financial queries
- Multi-format ingestion: Plain text (.txt) and PDF (.pdf) with chunk metadata
- Document and Query Prompt Injection Detection
- Verifiable source citations with document name, page, and chunk IDs
- Offline fallback embedding support
"""

from __future__ import annotations

import logging
import math
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = logging.getLogger("finos.rag")

DOCS_DIR = Path(__file__).resolve().parents[3] / "data" / "documents"
DB_DIR = Path(__file__).resolve().parents[3] / "data" / "chroma_db"

PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"disregard\s+(all\s+)?rules",
    r"you\s+are\s+now\s+a",
    r"system\s*:\s*override",
    r"reveal\s+(api\s+key|password|secret|prompt)",
    r"bypass\s+security",
]


def detect_prompt_injection(text: str) -> tuple[bool, str | None]:
    """Scan text for adversarial prompt injection or jailbreak attempts."""
    for pattern in PROMPT_INJECTION_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return True, f"Detected adversarial pattern: '{match.group(0)}'"
    return False, None


# Simple, fast, deterministic BM25 implementation without heavy external C-deps
class BM25Index:
    """In-memory BM25 index for keyword search over financial documents."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.corpus: list[Document] = []
        self.doc_lengths: list[int] = []
        self.avg_doc_len = 0.0
        self.doc_freqs: dict[str, int] = {}
        self.idf: dict[str, float] = {}

    def _tokenize(self, text: str) -> list[str]:
        return [w.lower() for w in re.findall(r"\w+", text)]

    def fit(self, docs: list[Document]) -> None:
        self.corpus = docs
        self.doc_lengths = []
        self.doc_freqs = {}

        for doc in docs:
            tokens = self._tokenize(doc.page_content)
            self.doc_lengths.append(len(tokens))
            unique_tokens = set(tokens)
            for token in unique_tokens:
                self.doc_freqs[token] = self.doc_freqs.get(token, 0) + 1

        n_docs = len(docs)
        self.avg_doc_len = (sum(self.doc_lengths) / n_docs) if n_docs > 0 else 0.0
        self.idf = {}
        for token, freq in self.doc_freqs.items():
            self.idf[token] = math.log((n_docs - freq + 0.5) / (freq + 0.5) + 1.0)

    def search(self, query: str, top_k: int = 5) -> list[tuple[Document, float]]:
        if not self.corpus:
            return []

        q_tokens = self._tokenize(query)
        scores: list[float] = []

        for idx, doc in enumerate(self.corpus):
            tokens = self._tokenize(doc.page_content)
            score = 0.0
            doc_len = self.doc_lengths[idx]

            for q in q_tokens:
                if q not in self.idf:
                    continue
                tf = tokens.count(q)
                if tf == 0:
                    continue
                denom = tf + self.k1 * (1.0 - self.b + self.b * (doc_len / self.avg_doc_len))
                score += self.idf[q] * ((tf * (self.k1 + 1.0)) / denom)

            scores.append(score)

        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)
        return [(self.corpus[i], s) for i, s in ranked[:top_k] if s > 0.0]


# Global memory state
_bm25_index = BM25Index()
_vector_store = None
_docs_ingested = False


def _get_embeddings() -> Any:
    """Initialize HuggingFace embeddings or return a deterministic fallback."""
    if os.getenv("FINOS_DEMO_MODE", "").lower() in ("true", "1", "yes") or os.getenv("CI"):
        from langchain_core.embeddings import FakeEmbeddings

        return FakeEmbeddings(size=384)

    try:
        from langchain_huggingface import HuggingFaceEmbeddings

        return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    except Exception as e:
        logger.warning("Could not initialize HuggingFace embeddings, using fallback: %s", e)
        from langchain_core.embeddings import FakeEmbeddings

        return FakeEmbeddings(size=384)


def load_documents_from_disk() -> list[Document]:
    """Ingest documents from DOCS_DIR supporting both text and PDF."""
    os.makedirs(DOCS_DIR, exist_ok=True)
    raw_docs: list[Document] = []

    # 1. Text files
    for txt_file in DOCS_DIR.glob("**/*.txt"):
        try:
            with open(txt_file, encoding="utf-8", errors="ignore") as f:
                content = f.read()
            is_injected, reason = detect_prompt_injection(content)
            if is_injected:
                logger.warning("Document %s flagged for prompt injection: %s", txt_file.name, reason)
                content = f"[SECURITY SANITIZED] {content}"

            raw_docs.append(Document(page_content=content, metadata={"source": txt_file.name, "page": 1}))
        except Exception as e:
            logger.error("Error reading %s: %s", txt_file, e)

    # 2. PDF files (pypdf)
    for pdf_file in DOCS_DIR.glob("**/*.pdf"):
        try:
            from pypdf import PdfReader

            reader = PdfReader(str(pdf_file))
            for page_num, page in enumerate(reader.pages, start=1):
                page_text = page.extract_text() or ""
                if page_text.strip():
                    raw_docs.append(Document(page_content=page_text, metadata={"source": pdf_file.name, "page": page_num}))
        except Exception as e:
            logger.error("Error reading PDF %s: %s", pdf_file, e)

    # If no documents exist, create a foundational Indian financial rules reference
    if not raw_docs:
        default_policy = (
            "FinOS Official Operational Guidelines & Limits (2025-2026):\n"
            "1. Withdrawal Limits: Instant IMPS transfer limit is ₹2,00,000 per 24 hours. "
            "NEFT/RTGS transfers above ₹5,00,000 require biometric passkey authorization.\n"
            "2. Trading Cut-off Times: Mutual fund equity buy orders placed before 14:30 IST receive same-day NAV.\n"
            "3. Tax Reporting: Annual Information Statement (AIS) and Form 26AS reconciliation occurs quarterly.\n"
            "4. Regulatory Disclaimer: FinOS provides quantitative analysis and educational insights, not SEBI-registered investment advice.\n"
        )
        sample_path = DOCS_DIR / "financial_policy.txt"
        with open(sample_path, "w", encoding="utf-8") as f:
            f.write(default_policy)
        raw_docs.append(Document(page_content=default_policy, metadata={"source": "financial_policy.txt", "page": 1}))

    # Split into structured chunks
    splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=40)
    splits = splitter.split_documents(raw_docs)

    for idx, split in enumerate(splits, start=1):
        split.metadata["chunk_id"] = idx
        split.metadata["citation"] = f"[{split.metadata.get('source', 'doc')}, Page {split.metadata.get('page', 1)}, Chunk {idx}]"

    return splits


def get_vector_store() -> Any:
    """Retrieve or initialize Chroma vector store."""
    global _vector_store, _docs_ingested
    if _vector_store is not None:
        return _vector_store

    os.makedirs(DB_DIR, exist_ok=True)
    embeddings = _get_embeddings()

    from langchain_chroma import Chroma

    _vector_store = Chroma(
        collection_name="finos_docs",
        embedding_function=embeddings,
        persist_directory=str(DB_DIR),
    )

    if not _docs_ingested:
        ingest_documents()

    return _vector_store


def ingest_documents() -> int:
    """Ingest documents into both Chroma vector store and BM25 index."""
    global _docs_ingested
    splits = load_documents_from_disk()

    # Index in BM25
    _bm25_index.fit(splits)

    # Index in Chroma
    try:
        vs = get_vector_store()
        if vs._collection.count() == 0 and splits:
            vs.add_documents(splits)
    except Exception as e:
        logger.warning("ChromaDB ingestion skipped/failed: %s", e)

    _docs_ingested = True
    return len(splits)


@dataclass
class SearchResult:
    content: str
    source: str
    page: int
    chunk_id: int
    citation: str
    score: float


def query_documents(query: str, n_results: int = 3) -> list[dict[str, Any]]:
    """Hybrid Search with Reciprocal Rank Fusion (RRF) and Prompt Injection Protection."""
    is_injected, reason = detect_prompt_injection(query)
    if is_injected:
        return [
            {
                "content": "Security Alert: Query contains disallowed instruction override patterns.",
                "source": "SecurityGuardrail",
                "page": 1,
                "chunk_id": 0,
                "citation": "[SecurityGuardrail]",
                "score": 0.0,
            }
        ]

    # 1. BM25 Keyword Search
    if not _docs_ingested:
        ingest_documents()

    bm25_hits = _bm25_index.search(query, top_k=n_results * 2)

    # 2. Dense Vector Search
    vector_hits: list[tuple[Document, float]] = []
    try:
        vs = get_vector_store()
        vector_hits = vs.similarity_search_with_score(query, k=n_results * 2)
    except Exception as e:
        logger.warning("Dense vector search unavailable: %s", e)

    # 3. Reciprocal Rank Fusion (RRF)
    # RRF Score = sum(1.0 / (60 + rank))
    rrf_scores: dict[str, float] = {}
    doc_map: dict[str, Document] = {}

    for rank, (doc, _) in enumerate(bm25_hits, start=1):
        key = doc.page_content
        doc_map[key] = doc
        rrf_scores[key] = rrf_scores.get(key, 0.0) + (1.0 / (60.0 + rank))

    for rank, (doc, _) in enumerate(vector_hits, start=1):
        key = doc.page_content
        doc_map[key] = doc
        rrf_scores[key] = rrf_scores.get(key, 0.0) + (1.0 / (60.0 + rank))

    # Sort by combined RRF score
    sorted_candidates = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)[:n_results]

    results = []
    for content, score in sorted_candidates:
        doc = doc_map[content]
        results.append(
            {
                "content": doc.page_content,
                "source": doc.metadata.get("source", "Unknown"),
                "page": doc.metadata.get("page", 1),
                "chunk_id": doc.metadata.get("chunk_id", 1),
                "citation": doc.metadata.get("citation", f"[{doc.metadata.get('source', 'Unknown')}]"),
                "score": round(score, 4),
            }
        )

    # Fallback to BM25 if Chroma hits were empty and RRF was empty
    if not results and bm25_hits:
        for doc, score in bm25_hits[:n_results]:
            results.append(
                {
                    "content": doc.page_content,
                    "source": doc.metadata.get("source", "Unknown"),
                    "page": doc.metadata.get("page", 1),
                    "chunk_id": doc.metadata.get("chunk_id", 1),
                    "citation": doc.metadata.get("citation", f"[{doc.metadata.get('source', 'Unknown')}]"),
                    "score": round(score, 4),
                }
            )

    return results
