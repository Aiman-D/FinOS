# FinOS 60-Second Demo & Interview Script

This script is structured for technical interviews, hiring manager screens, and portfolio demonstrations.

---

## 🚀 60-Second Walkthrough Setup

```bash
# 1. Start FinOS in offline demo mode (no API keys required)
make demo
```
*Open `http://localhost:5173` in your browser.*

---

## ⏱️ Step-by-Step Talk Track

### 00:00 - 00:15 | The Pitch & Problem Statement
> *"Hi! Most personal finance applications are either static spreadsheets that don't automate decisions, or generic ChatGPT wrappers that hallucinate math. I built **FinOS**—an autonomous multi-agent financial operating system tailored for Indian retail investors under Finance Act 2024. It combines a LangGraph swarm with deterministic math engines so zero calculations are left to LLM guesswork."*

### 00:15 - 00:30 | Multi-Agent Swarm & Autopilot Tradeoff
1. Navigate to **Financial Agents** (`/console`).
2. Toggle **Autopilot ON**.
3. Input prompt:
   ```text
   Should I prepay my 8.75% home loan or invest in an equity mutual fund?
   ```
4. **Observe in UI:**
   - Active agent tags appear in real-time (`portfolio_agent`, `debt_agent`, `tax_agent`).
   - The response renders streamed token chunks with quantitative calculations:
     - Effective post-tax debt cost (6.30% under 30% tax bracket with Section 24b).
     - Net post-tax equity CAGR (10.50% after 12.5% LTCG).
     - Concrete mathematical advantage (+₹4.20 Lakh over 5 years).
   - Point out the regulatory disclaimer banner at the top and footer.

### 00:30 - 00:45 | Quality Gate & Observability
1. Navigate to **Quality Gate** (`/evals`).
2. Point out:
   - Live continuous evaluation metrics (Pass Rate, Hallucination Score, Routing Accuracy, Latency).
3. In terminal, run:
   ```bash
   curl http://localhost:8000/metrics
   ```
   - Highlight Prometheus exposition text (`finos_http_requests_total`, `finos_agent_invocations_total`, `finos_eval_pass_rate`).
   - Mention `X-Request-ID` correlation middleware across all requests.

### 00:45 - 01:00 | Engineering Depth & Architecture Highlights
> *"Under the hood:
> 1. **Zero-Guesswork Math:** Tax Act 2024 (Section 115BAC, 87A rebate, Budget 2024 capital gains) and date-based Newton-Raphson XIRR tested via Hypothesis property-based invariants.
> 2. **Hybrid RAG:** In-memory BM25 + ChromaDB dense vectors merged via Reciprocal Rank Fusion with prompt-injection filtering.
> 3. **Passkey Security:** FIDO2 WebAuthn with 5-minute challenge TTL and replay protection.
> 4. **Reliability:** 42 passing tests and a 35-case golden evaluation suite that runs 100% offline in CI without external key dependencies."*

---

## 🎯 High-Probability Interview Questions & Answers

**Q: How do you prevent LLMs from giving incorrect tax calculations?**
> *A: LLMs never calculate numbers directly in FinOS. The Supervisor agent extracts parameters (gross income, deductions, holding dates) and dispatches them to our typed Python engines in `src/finos/tools/tax.py`. The engines compute the exact statutory math, which the LLM merely translates into plain English.*

**Q: Why Reciprocal Rank Fusion instead of simple vector cosine similarity?**
> *A: In Indian financial documents, critical data often hinges on exact alphanumeric tokens like 'Section 115BAC' or '₹1,50,000'. Dense vector models often treat these as generic embeddings, leading to false negatives. BM25 catches exact keyword matches, ChromaDB captures semantic meaning, and RRF blends them without needing arbitrary score threshold tuning.*
