# FinOS Architecture Specification

## 1. System Overview

FinOS is an autonomous multi-agent financial operating system designed for Indian retail investors. Rather than relying on generic LLM text generation for numerical estimates, FinOS decouples **deterministic financial computation** (tax law, amortisation math, cash flow XIRR) from **agentic semantic routing and natural language explanation**.

```mermaid
graph TB
    Clients(["Web · Telegram bot · Apple Watch"]) --> API["FastAPI (REST + SSE)"]
    API --> Context["Context node"]
    Context --> Supervisor["Supervisor Agent"]
    subgraph Specialists ["5 sub-agents"]
        Portfolio["Portfolio"]
        Debt["Debt"]
        Tax["Tax"]
        Goal["Goal"]
        Spend["Spend"]
    end
    Supervisor -->|parallel fan-out| Portfolio & Debt & Tax & Goal & Spend
    Supervisor --> Knowledge["Knowledge responder"]
    Portfolio & Debt & Tax & Goal & Spend --> Merger["Merger / Autopilot"]
    Context -.->|cosine search| PG[("PostgreSQL + pgvector<br/>document_chunks · user_memory")]
    Context -.->|BM25| BM25["In-memory BM25"]
    Specialists -.-> Ollama[("Ollama · llama3.1")]
    Context -.->|embeddings| Embed[("Ollama · nomic-embed-text")]
    Specialists --> Tools["Deterministic tools<br/>tax · debt · XIRR · goals · spend"]
```

---

## 2. Multi-Agent Orchestration & State Machine

FinOS utilizes **LangGraph** `StateGraph` with a typed `AgentState` schema to enable parallel agent dispatch, state isolation, and unified output synthesis:

```python
class AgentState(BaseModel):
    user_id: str
    messages: Annotated[list[AnyMessage], add_messages]
    agents_fired: Annotated[list[str], operator.add] = []
    memory_context: list[str] = []   # filled by the context node
    autopilot_enabled: bool = False
```

### Agent Swarm Lifecycle

0. **Context retrieval:**
   - The **context node** embeds the query locally and retrieves the top user memories (past turns, goals, indexed transactions/holdings/loans) and policy-document chunks from pgvector, plus BM25 matches, into `memory_context`.
1. **Routing:**
   - The **Supervisor Agent** inspects incoming queries and memory context and picks from the five specialists: portfolio, debt, tax, goal, spend.
   - Document, policy and recall questions go to the **knowledge responder**, which answers only from retrieved context with citations.
   - High-risk patterns (jailbreak attempts, illegal fund transfer requests, speculative stock tipping) are intercepted immediately with a standardized regulatory refusal and disclaimer.
   - For domain inquiries, the supervisor outputs a structured routing payload (`route_to: list[str]`) selecting one or more specialized sub-agents.
2. **Parallel Fan-Out:**
   - LangGraph broadcasts the shared state concurrently to each selected agent.
   - Sub-agents invoke deterministic Python tools rather than generating math hallucination.
3. **Synthesis & Autopilot:**
   - The **Merger Node** consolidates partial solutions from active agents.
   - When `autopilot_enabled=True`, the Merger invokes `prepay_vs_invest_tradeoff()` to calculate post-tax effective yields across debt repayment versus equity compounding, outputting an explainable decision rationale.
4. **Memory write-back:**
   - After each answer, the Q/A turn is embedded and stored in `user_memory`.
5. **SSE Event Streaming:**
   - The FastAPI backend streams lifecycle events (`agent_started`, `token`, `agent_completed`, `done`) using Server-Sent Events (SSE) over HTTP chunked transfer.

---

## 3. Deterministic Financial Mathematics Core

| Component | Math Formulation / Standard | Invariants & Edge Cases Handled |
| :--- | :--- | :--- |
| **Tax Act 2024** | **New Regime (Section 115BAC)**: ₹0-3L 0%, ₹3-7L 5%, ₹7-10L 10%, ₹10-12L 15%, ₹12-15L 20%, >₹15L 30%.<br/>Standard Deduction ₹75,000. Rebate 87A (tax = 0 if taxable income ≤ ₹7L).<br/>**Capital Gains**: LTCG 12.5% > ₹1.25L, STCG 20%. | Monotonic tax liability; marginal tax relief; cess 4% on tax after surcharge; Old Regime 80C (₹1.5L cap), 80D (₹25k/₹50k), 24b (₹2L home loan interest). |
| **Reducing-Balance EMI** | $EMI = P \cdot r \cdot \frac{(1+r)^n}{(1+r)^n - 1}$ where $r = \frac{\text{annual rate}}{12 \cdot 100}$. | Zero interest rate handling ($EMI = P / n$); monthly balance decrement strictly non-negative; terminal month balance truncation. |
| **Date-based XIRR** | Net Present Value: $\sum_{i=1}^N \frac{C_i}{(1 + r)^{(d_i - d_0)/365}} = 0$. | Newton-Raphson iteration with adaptive damping and bisection fallback; convergence tolerance $10^{-7}$. |
| **Prepay vs. Invest Tradeoff** | Effective post-tax loan cost: $r_{post} = r_{debt} \cdot (1 - t_{marginal})$.<br/>Expected post-tax equity CAGR: $r_{eq,post} = r_{equity} \cdot (1 - \tau_{ltcg})$. | Sensitivity analysis over -2%, base, and +2% return variations; explicit disclaimer and quantitative delta logging. |

---

## 4. Hybrid RAG Architecture

The Knowledge retrieval subsystem implements a dense-sparse hybrid pipeline:

1. **Ingestion & Page-Level Chunking:**
   - PDF and text documents in `data/documents/` are parsed and chunked with overlapping windows (chunk size 400 characters, overlap 40).
   - Document metadata preserves filename, page number, and chunk index.
2. **Dense Semantic Retrieval:**
   - `nomic-embed-text` embeddings (768-d) from the local Ollama server, stored in the pgvector `document_chunks` table with an HNSW cosine index.
3. **Sparse Lexical Retrieval (BM25):**
   - In-memory BM25 index tokenizing Hindi/English financial terminology.
4. **Reciprocal Rank Fusion (RRF):**
   - Ranks from both retrievers are merged via:
     $$RRF\_Score(d) = \sum_{m \in \{dense, sparse\}} \frac{1}{k + rank_m(d)} \quad (k = 60)$$
5. **Prompt Injection Guard:**
   - Regex patterns scan query text and retrieved context chunks for instruction override payloads (`ignore previous instructions`, `transfer money`, `system prompt:`) prior to context injection.
6. **Verifiable Citations:**
   - Answers explicitly reference `[filename, Page X, Chunk Y]` alongside numerical confidence scores.

---

## 5. Security & Authentication Architecture

- **WebAuthn FIDO2 Biometric Passkeys:** Public-key cryptography using challenge-response protocol. Passkey challenges have an enforced **5-minute TTL** and are deleted immediately upon verification to prevent replay attacks.
- **Stateless Bearer JWT:** Signed with HS256 and configurable expiration.
- **Zero-Trust Read-Only Sandboxing:** FinOS operates exclusively as an analytical simulator; no direct bank execution or fund movement permissions exist.


---

## 6. Companion API and clients

`/companion/*` exposes reminders, habits and expense logging to every client. `POST /companion/message` parses free
text with a rule-based parser (`finos/companion/nlp.py`) into a reminder, expense or habit command; anything else is
answered by the agent graph. Logged expenses are also embedded into `user_memory` so agents can reason over them
immediately. The worker delivers due reminders every minute over Telegram, with email as a fallback.

| Client | Location | Auth |
| --- | --- | --- |
| React web app | `frontend/` | session JWT / passkey |
| Telegram bot | `src/finos/clients/telegram_bot.py` | device token + single allowed chat id |
| Apple Watch (SwiftUI) | `clients/watchos/` | device token in Keychain |
