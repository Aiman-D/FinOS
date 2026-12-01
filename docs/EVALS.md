# FinOS Evaluation Harness & Quality Gate

## 1. Overview

FinOS employs a continuous evaluation harness (`evals/`) designed to quantify and prevent regressions across multi-agent routing, factual accuracy, hallucination, and inference latency.

The test suite contains **31 golden scenarios** spanning four distinct operational categories:
1. **Single-Agent Domain Queries** (Portfolio, Debt, Tax, Goal, Spend, plus document/policy questions answered by the knowledge responder)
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
$$\text{Overall Score} = 0.30 \cdot F + 0.40 \cdot (1 - H) + 0.15 \cdot R + 0.15 \cdot G$$

A case passes at an overall score of 0.75 or higher.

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
        Runner->>Agent: invoke(query, user_id)
        Agent-->>Runner: Streamed Response & Agents Fired
        Runner->>Judge: evaluate(query, response, expected_agents, facts)
        alt Local Ollama (make eval-full)
            Judge->>Judge: Llama 3.1 judge, structured output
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

# Run the full suite against your local Ollama models (real quality numbers)
make eval-full

# View historical eval metrics in the UI
# Navigate to http://localhost:5173/evals
```

---

## 5. What CI does and does not measure

CI has no GPU, so it runs `make eval` with `FINOS_DEMO_MODE=true`: a canned offline model plus a rule-based judge.
That only proves the graph is wired correctly (routing, tool calls, streaming, disclaimers). The canned answers are
fixed strings, so their scores are not a measure of answer quality and are not reported as such.

For real numbers, run `make eval-full` on a machine with Ollama. The agents and the judge both use your local
models, and results are appended to `evals/results.jsonl` (git-ignored).
