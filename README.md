<div align="center">

# FinOS

### Self-hosted multi-agent financial assistant for Indian retail investors

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg?logo=fastapi)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-orange.svg)](https://langchain-ai.github.io/langgraph/)
[![Ollama](https://img.shields.io/badge/LLM-Ollama%20%C2%B7%20Llama%203.1-black.svg)](https://ollama.com)
[![pgvector](https://img.shields.io/badge/Vectors-PostgreSQL%20%2B%20pgvector-336791.svg)](https://github.com/pgvector/pgvector)

> **Disclaimer:** FinOS is an educational and analytical tool, not a SEBI-registered investment advisory service.

</div>

---

## What it is

FinOS tracks a user's portfolio, loans, taxes, goals and spending, and answers questions about them through a
LangGraph **Supervisor** that routes each query to five specialist sub-agents. All inference runs on a local
**Ollama** server (Llama 3.1) and all retrieval runs on **PostgreSQL + pgvector**, so financial data never
leaves the machine FinOS is deployed on.

The same REST API backs three clients: the **React web app**, a **Telegram bot** and an **Apple Watch app**,
which all support natural-language reminders, habit tracking and expense logging.

## Architecture

```mermaid
graph TB
    Clients(["Web · Telegram bot · Apple Watch"]) --> API["FastAPI REST + SSE"]
    API --> Context["Context node<br/>pgvector memory + hybrid RAG"]
    Context --> Supervisor["Supervisor Agent<br/>(intent routing + guardrails)"]

    subgraph Specialists ["5 specialist sub-agents (run in parallel)"]
        Portfolio["Portfolio<br/>holdings · XIRR · rebalancing"]
        Debt["Debt<br/>EMIs · amortisation · prepay vs invest"]
        Tax["Tax<br/>Finance Act 2024 · regimes · capital gains"]
        Goal["Goal<br/>step-up SIP · affordability"]
        Spend["Spend<br/>categories · recurring · anomalies"]
    end

    Supervisor --> Portfolio & Debt & Tax & Goal & Spend
    Supervisor --> Knowledge["Knowledge responder<br/>(answers from retrieved context, with citations)"]
    Portfolio & Debt & Tax & Goal & Spend --> Merger["Merger / Autopilot<br/>surfaces trade-offs with numbers"]

    subgraph Local ["Runs locally"]
        Ollama[("Ollama<br/>llama3.1 + nomic-embed-text")]
        PG[("PostgreSQL + pgvector<br/>document_chunks · user_memory")]
    end
    Context -.-> PG
    Specialists -.-> Ollama
    Worker["Background worker<br/>reminders · nightly checks"] --> Alerts(["WhatsApp · Email · Telegram · Web Push"])
```

### How a question is answered

1. **Context node** embeds the question with `nomic-embed-text` (via Ollama) and pulls the top matches from
   pgvector: the user's long-term memory (past turns, stated goals, *indexed financial records* such as
   transactions and loans) and the most relevant policy-document chunks (BM25 + pgvector, fused with
   Reciprocal Rank Fusion).
2. **Supervisor** classifies intent with structured output and fans out to one or more of the five specialists.
3. Each **specialist** calls deterministic tools in `src/finos/tools/` for every number it reports. The LLM
   explains; it does not do the arithmetic.
4. **Merger** combines multi-agent answers and surfaces conflicts (e.g. *prepay the loan* vs *invest the surplus*).
5. The turn is written back to pgvector as memory.

## Companion features (Web, Telegram, Apple Watch)

`POST /companion/message` takes free text and either runs a command or forwards it to the agents:

| You say | What happens |
| --- | --- |
| `remind me to pay rent tomorrow at 9am` | Creates a reminder; the worker delivers it over Telegram (email fallback) |
| `spent 450 on swiggy` | Logs a ₹450 *Food Delivery* transaction and indexes it into pgvector |
| `did gym` | Marks the habit done for today and returns the streak |
| `can I afford a ₹60k phone this month?` | Runs the full multi-agent graph |

Other endpoints: `GET /companion/summary`, `/companion/reminders`, `/companion/habits`, `POST /companion/expenses`,
`POST /companion/habits/{name}/log`. Device clients authenticate with long-lived tokens from `POST /auth/device-token`.

- **Telegram bot:** [`src/finos/clients/telegram_bot.py`](src/finos/clients/telegram_bot.py) (long polling, single allowed chat)
- **Apple Watch app:** [`clients/watchos/`](clients/watchos/) (SwiftUI; dictation input, spend glance, habit check-off)

## Quick start

```bash
# 1. Local models
ollama pull llama3.1
ollama pull nomic-embed-text

# 2. Everything else (Postgres+pgvector, Redis, API, worker, web)
cp .env.example .env
docker compose up -d --build          # add --profile telegram to start the bot too
```

Or run without Docker: `make install && make dev` with Ollama and a pgvector-enabled Postgres running locally.

Open `http://localhost:5173`. Seed demo data with `make seed` (`demo@finos.ai` / `password123`) or register
with a WebAuthn passkey.

## Deterministic finance toolkit (`src/finos/tools/`)

- **Tax (`tax.py`):** FY 2024-25 new regime (Section 115BAC slabs, ₹75k standard deduction, Section 87A rebate)
  and old regime (80C, 80D, 24(b)); Budget 2024 capital gains (12.5% LTCG above ₹1.25L, 20% STCG); 4% cess.
- **Debt (`debt.py`):** reducing-balance amortisation, avalanche vs snowball payoff, prepayment savings,
  prepay-vs-invest trade-off.
- **Portfolio (`portfolio.py`):** date-based XIRR (Newton-Raphson with bisection fallback), drift and rebalancing.
- **Goals / Spend:** step-up SIP projections, category roll-ups, recurring-payment and anomaly detection.

Tools use `Decimal` arithmetic and are covered by unit and Hypothesis property-based tests.

## MCP server

`finos-mcp` exposes the toolkit above, plus the companion actions, over the
[Model Context Protocol](https://modelcontextprotocol.io). Any MCP client (Claude Code, Claude Desktop, Cursor, ...)
can then answer questions using FinOS's exact numbers.

- **Read (~30 tools):** holdings, XIRR, benchmark, drift and rebalancing; loans, amortisation, payoff order,
  prepayment and prepay-vs-invest; regime comparison, capital gains, 80C, advance tax and loss harvesting; goals;
  transactions, category spend, anomalies, subscriptions and lifestyle creep; policy-document search; daily summary.
- **Write:** `log_expense`, `create_reminder`, `cancel_reminder` and `log_habit`. Expenses are indexed into memory
  the same way the companion API does it, and reminders are delivered by the worker.

The server reads the same database as the API (`DATABASE_URL`, or the local `finos.db` SQLite file). Raw SQL is
not exposed. Any MCP client can use it, including local-model agents such as LM Studio, Goose, Cline, Continue or
oterm with Ollama.

### Local (stdio)

The client launches the server on the same machine. No API server or login is needed: it acts for one user, set
with `FINOS_USER_ID` (default `demo@finos.ai`).

```bash
pip install -e .
claude mcp add finos --env FINOS_USER_ID=demo@finos.ai --env DATABASE_URL="$DATABASE_URL" -- "$PWD/.venv/bin/finos-mcp"
```

For Claude Desktop, add the following to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "finos": {
      "command": "/absolute/path/to/FinOS/.venv/bin/finos-mcp",
      "env": { "FINOS_USER_ID": "demo@finos.ai", "DATABASE_URL": "sqlite:////absolute/path/to/FinOS/finos.db" }
    }
  }
}
```

Use an absolute `DATABASE_URL`: MCP clients start the server from their own working directory, so the default
relative `finos.db` would resolve to the wrong place. Try it with `npx @modelcontextprotocol/inspector .venv/bin/finos-mcp`.

### Fewer tools for small models

Small local models (e.g. Llama 3.1 8B) choose tools far better from a short list. Expose only the groups you need
with `--tools` or `FINOS_MCP_TOOLS`:

| Group | Tools |
| --- | --- |
| `portfolio` | holdings, XIRR, benchmark, drift, rebalance, SIP projection, CAGR |
| `debt` | loans, amortisation, payoff order, prepayment savings, prepay vs invest, utilisation, loan simulator |
| `tax` | regime comparison, capital gains, 80C, advance tax, loss harvesting |
| `goals` | goals, progress, gaps, monthly SIP needed, purchase impact, new-goal planner |
| `spend` | transactions, category breakdown, anomalies, subscriptions, lifestyle creep |
| `docs` | policy-document search |
| `companion` | daily summary, log expense, reminders (create/list/cancel), log habit |

```bash
FINOS_MCP_TOOLS=portfolio,spend .venv/bin/finos-mcp
```

### Remote (Streamable HTTP)

For browser or remote clients (Open WebUI, another machine, a phone), serve over HTTP. Every request must carry a
FinOS JWT, the same one the web app and Apple Watch use, and each call acts for that token's user, so one server
can serve several users. `FINOS_USER_ID` is ignored in this mode.

```bash
JWT_SECRET=<same as the API> .venv/bin/finos-mcp --http --host 127.0.0.1 --port 8765
```

- Endpoint: `http://<host>:8765/mcp`, with header `Authorization: Bearer <token>`.
- Get a token from `POST /auth/token`, or a long-lived one (up to 365 days) from `POST /auth/device-token`.
- The server refuses to bind to a non-loopback host while `JWT_SECRET` is the development default.
  Put it behind HTTPS (a reverse proxy) before exposing it beyond your machine.
- Behind a proxy, set `FINOS_MCP_PUBLIC_URL` to the public endpoint URL, and `FINOS_API_URL` to the FinOS API.

## Security

- WebAuthn passkeys with single-use, 5-minute challenges; HS256 JWTs on every route
- Prompt-injection screening on both ingested documents and user queries before retrieval
- Read-only by design: agents can analyse and recommend, never move money
- Prometheus metrics at `GET /metrics`; `X-Request-ID` tracing on every request

See [docs/SECURITY.md](docs/SECURITY.md).

## Testing and evaluation

```bash
make test        # pytest (unit + Hypothesis); uses a canned offline model, no Ollama needed
make eval        # wiring smoke check with the canned model (what CI runs)
make eval-full   # real evaluation: runs the golden suite against your local Ollama, graded by an Ollama judge
```

The canned offline model (`FINOS_DEMO_MODE=true`) exists only so CI can exercise the graph without a GPU.
Its scores say nothing about answer quality; use `make eval-full` for that. See [docs/EVALS.md](docs/EVALS.md).

## Docs

- [Architecture](docs/ARCHITECTURE.md)
- [Design decisions](docs/DECISIONS.md)
- [Evaluation harness](docs/EVALS.md)
- [Security & threat model](docs/SECURITY.md)
