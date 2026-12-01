# Architectural Decision Records (ADRs)

This document records the foundational architectural decisions made in FinOS, including the context, considered alternatives, and engineering rationale.

---

## ADR-001: LangGraph StateGraph vs. Linear Chains or AutoGen

- **Status:** Accepted
- **Context:**
  FinOS requires orchestrating specialized agents (Tax, Debt, Portfolio, Knowledge, Goal, Spend) that must collaborate on multifaceted queries (e.g., *"Should I prepay my 8.75% home loan or invest in an index fund considering my 30% tax bracket?"*).
- **Alternatives Considered:**
  1. *Sequential LangChain / LlamaIndex chains:* Highly brittle; cannot support dynamic fan-out or cyclic state transitions.
  2. *AutoGen conversational multi-agent chat:* Conversational convergence is unpredictable, prone to token blowup, and lacks deterministic execution guarantees.
  3. *LangGraph `StateGraph`:* Directed acyclic/cyclic graphs with strictly typed state dictionaries and explicit routing conditions.
- **Decision:**
  Adopt **LangGraph** with a centralized Supervisor node and fan-out/fan-in topology.
- **Consequences:**
  - Guaranteed state convergence at the Merger node.
  - Granular event streaming (`on_chain_start`, `on_chat_model_stream`, `on_chain_end`) for real-time frontend visualization.
  - Predictable execution cost and latency.

---

## ADR-002: Deterministic Python Mathematics Engines vs. LLM Arithmetic

- **Status:** Accepted
- **Context:**
  Large Language Models consistently hallucinate numerical computations, compounding formulas, tax slab boundaries, and amortisation tables. In financial systems, numerical inaccuracies destroy user trust and violate regulatory standards.
- **Alternatives Considered:**
  1. *Few-shot prompt engineering:* LLM generates raw numbers. In practice, compound interest and progressive tax slabs fail unpredictably.
  2. *Code-Interpreter / Python REPL at runtime:* High latency, unpredictable code generation, and arbitrary code execution security risk.
  3. *Pre-compiled, deterministic Python mathematical modules exposed as LangChain tools:* Exact, testable, and verified via property-based testing (Hypothesis).
- **Decision:**
  Implement standalone, zero-LLM numerical engines in `src/finos/tools/` (`tax.py`, `debt.py`, `portfolio.py`) adhering to Finance Act 2024 / FY 2024-25 and standard financial math (Newton-Raphson XIRR, reducing-balance amortisation).
- **Consequences:**
  - 100% mathematical precision with invariant property tests.
  - LLMs are relegated solely to intent extraction, parameter binding, and natural language communication.

---

## ADR-003: Hybrid Search (BM25 + pgvector Dense Retrieval with RRF) vs. Pure Vector Search

- **Status:** Accepted
- **Context:**
  Indian financial documents frequently contain alphanumeric codes, exact statutory section references (e.g., `115BAC`, `80CCD(1B)`, `Section 24(b)`), and specific monetary figures that dense semantic embeddings frequently blur or miss.
- **Alternatives Considered:**
  1. *Vector-only search:* Fails on exact section numbers or precise policy thresholds.
  2. *Keyword-only search (BM25 alone):* Fails on conceptual or semantic queries (e.g., *"What is the cooling period for withdrawing cash?"*).
  3. *Hybrid Search with Reciprocal Rank Fusion (RRF):* Combines sparse lexical BM25 rankings with dense vector similarity scores.
- **Decision:**
  Implement a lightweight, self-contained hybrid search engine combining an in-memory BM25 index with pgvector cosine search over local Ollama embeddings, merged via Reciprocal Rank Fusion ($k=60$). Using pgvector keeps documents, memory and relational data in one Postgres instance instead of a separate vector database.
- **Consequences:**
  - Precise keyword recall for tax sections and policy numbers alongside semantic understanding for natural language queries.
  - Document citations formatted as `[source, Page X, Chunk Y]`.

---

## ADR-004: FIDO2 WebAuthn Passkeys + JWT vs. Legacy Password Storage

- **Status:** Accepted
- **Context:**
  Traditional password authentication introduces credential stuffing, phishing, and database leak vulnerabilities. Modern fintech systems demand phishing-resistant biometric authentication.
- **Alternatives Considered:**
  1. *Username and hashed password only:* High vulnerability to credential reuse and phishing.
  2. *SMS OTP:* Vulnerable to SIM-swapping attacks and incurs ongoing SMS gateway API costs.
  3. *FIDO2 WebAuthn Passkeys:* Asymmetric public-key cryptography bound to the client origin with hardware-backed biometric verification (FaceID, TouchID, Windows Hello).
- **Decision:**
  Implement native WebAuthn passkey registration and authentication backed by SQLModel, issuing short-lived JWTs. Enforce a 5-minute challenge TTL and immediate server-side challenge invalidation upon verification to prevent replay attacks.
- **Consequences:**
  - Phishing-resistant authentication.
  - Graceful password fallback provided for automated integration testing and headless environments.

---

## ADR-005: Self-hosted inference (Ollama) instead of a cloud LLM API

- **Status:** Accepted (replaces the earlier Groq-hosted setup)
- **Context:**
  FinOS reasons over holdings, loans, salaries and transactions. Sending that to a third-party API is a privacy cost, and cloud keys add rate limits and billing.
- **Decision:**
  Run Llama 3.1 (chat, tool calling, structured output) and `nomic-embed-text` (embeddings) on a local Ollama server. Docker Compose ships an `ollama` service that pulls both models on first start.
- **Consequences:**
  - No financial data leaves the deployment.
  - Answer quality and latency depend on local hardware; an 8B model is weaker than large hosted models, so all numbers come from deterministic tools rather than the LLM.

---

## ADR-006: Canned offline model for CI only

- **Status:** Accepted
- **Context:** CI runners have no GPU and cannot host Ollama.
- **Decision:** `DemoChatModel` (enabled with `FINOS_DEMO_MODE=true`) returns canned, keyword-routed answers so unit tests and a smoke run can exercise graph wiring, tool calls and streaming.
- **Consequences:** CI catches wiring regressions only. Answer quality is measured with `make eval-full` against a real Ollama model; canned-model scores are not reported as quality metrics.
