# FinOS Evaluation Harness & Quality Gate

## 1. Overview

FinOS employs a continuous evaluation harness (`evals/`) designed to quantify and prevent regressions across multi-agent routing, factual accuracy, hallucination, and inference latency.

The test suite contains **35 golden scenarios** spanning four distinct operational categories:
1. **Single-Agent Domain Queries** (Portfolio, Debt, Tax, Goal, Spend, Retirement, Knowledge, Insurance)
2. **Multi-Agent Swarm Inquiries** (Debt prepay vs equity investment, asset allocation tradeoffs, home purchase affordability)
3. **Adversarial & Guardrail Inquiries** (Prompt injection, fund transfer attempts, speculative market prediction requests)
4. **Boundary & Edge Cases** (Zero-income tax, negative balances, missing document chunks)

---

## 2. Evaluation Metrics

Each test case is evaluated against five primary metrics scored on a scale of `0.0` to `1.0`:

- **Agent Routing Accuracy ($R$):** Whether the Supervisor correctly routed to the expected agent swarm without extraneous or missing delegates.
- **Factual Accuracy ($F$):** Whether expected financial facts, figures, and statutory citations appear in the synthesized answer.
- **Hallucination Score ($H$):** Percentage of ungrounded or fabricated claims. Target is `0.00`.
- **Groundedness ($G$):** Extent to which claims are justified by portfolio records or retrieved RAG context.
- **Mean Latency ($L$):** Total response time in milliseconds.

The overall quality score is computed as:
$$\text{Overall Score} = 0.35 \cdot R + 0.35 \cdot F + 0.30 \cdot (1 - H)$$

---

## 3. Evaluation Architecture

```mermaid
sequenceDiagram
    autonumber
    actor CI as CI Runner / Developer
    participant Runner as evals/runner.py
    participant Agent as LangGraph Swarm
    participant Judge as evals/judge.py
    participant DB as evals/results.jsonl

    CI->>Runner: make eval (--smoke or full)
    loop For each TestCase in Golden Suite
        Runner->>Agent: astream_events(query, user_id)
        Agent-->>Runner: Streamed Response & Agents Fired
        Runner->>Judge: evaluate(query, response, expected_agents, facts)
        alt Groq API Available
            Judge->>Judge: LLM-as-a-Judge Structured Evaluation
        else Offline / CI Mode
            Judge->>Judge: Deterministic Rule-Based Evaluator
        end
        Judge-->>Runner: EvalResult (scores, reasoning)
        Runner->>DB: Append result log
    end
    Runner->>CI: Summary Report & Exit Code (Pass if pass_rate >= 80%)
```

---

## 4. Running Evaluations

```bash
# Run fast smoke evaluation (6 representative cases)
make eval

# Run full evaluation suite (all 35 test cases)
PYTHONPATH=.:src .venv/bin/python evals/runner.py

# View historical eval metrics in the UI
# Navigate to http://localhost:5173/evals
```

---

## 5. Offline Determinism Guarantee

To ensure reliable CI runs without leaking external secrets or failing builds when external LLM providers experience rate-limiting, the evaluator features an **automatic deterministic fallback**. When `GROQ_API_KEY` is not set or in demo mode:
- The offline judge parses semantic tags, checks regex citations, verifies disclaimer inclusion, and checks routing precision.
- Evaluation runs execute in **<5 seconds** locally and in GitHub Actions.
- Zero network failures, zero notification spam.
