# FinOS Comprehensive Technical Audit

**Audit Date:** October 2026
**Auditor:** Senior Staff Engineer / AI Systems Architect
**Repository:** [https://github.com/Aiman-D/FinOS](https://github.com/Aiman-D/FinOS)
**Target Goal:** Production-grade AI Financial Operating System

---

## 1. Repository Structure & Code Mapping

FinOS combines a Python FastAPI backend orchestrating multi-agent workflows via LangGraph with a React 19 / Vite frontend, alongside AWS Cloud Development Kit (CDK) infrastructure artifacts.

### 1.1 Directory Breakdown

| Path | Primary Purpose | Status / Assessment |
|---|---|---|
| `src/finos/` | Core backend Python application package | Active. Contains FastAPI endpoints, LangGraph agent definitions, DB models, tools, and notification dispatchers. |
| `src/finos/agents/` | LangGraph multi-agent orchestration (Supervisor, Portfolio, Debt, Tax, Goal, Knowledge, etc.) | Core logic present, but Autopilot tradeoffs are purely prompt-based LLM guesses rather than deterministic math. Streaming is pseudo-streaming (bulk yield on completion). |
| `src/finos/tools/` | Tool implementations invoked by agents (database queries, calculations) | Mixed. `portfolio.py` calculates fake XIRR using single-year linear equation; `tax.py` queries non-existent tables (`tax_events`, `accounts`); `db.py` relies on brittle string replacements. |
| `src/finos/api/` | FastAPI routers (`auth`, `agent`, `data`, `main`) | Functional but missing route authentication on push/eval endpoints, missing rate limiting, hardcoded localhost CORS/RP-ID, and writes raw error traces to `error_log.txt`. |
| `src/finos/db/` | SQLModel models and database engine connection | Models lack foreign key relationships and use mismatched type identifiers (`user_id` as string vs integer `user.id`). Engine creates local `finos.db` SQLite fallback by default. |
| `src/finos/data/` | NSE client for Indian market prices | Typed HTTP client for NSE quote endpoints with validation. |
| `src/finos/push/` | Outbound alerts via Twilio/WhatsApp, Resend/Email, Telegram | Operational stubs, but background worker supplies incorrect user identifier (`user.id` integer instead of `email` string). |
| `src/lambda/` | AWS Lambda handler placeholder (`agent-runner`) | **Dead Code.** Legacy stub from CDK foundation; unreferenced by the current application runtime. |
| `frontend/` | React 19 + Vite + Framer Motion + Three.js web application | Active and builds cleanly. However, `npm run dev` script collides with backend port 8000; bundle is monolithic (1.8MB JS chunk without lazy-loading). |
| `evals/` | LLM-as-a-judge test suite and runner | Brittle. `runner.py` and `judge.py` explicitly fail if `GROQ_API_KEY` is absent or "mock", breaking CI pipelines when secrets are unavailable. Only 18 test cases exist despite claiming 50. |
| `data/` | Static documents for RAG, synthetic CSV data, sample holdings | Active. Contains document directory and mock data generators. |
| `migrations/` | Raw SQL scripts for Redshift and RDS Postgres | Incomplete. No Alembic migration environment exists despite `alembic` being declared in `pyproject.toml`. |
| `scripts/` | Seed scripts (`seed_demo_user.py`, `seed_mock_data.py`, `load_mock_data.py`) | Disjointed. `load_mock_data.py` hardcodes `sqlite:///finos.db` connection instead of respecting environment `DATABASE_URL`. |
| `tests/` | Pytest integration and unit tests | 18 passing tests, achieving only 44% overall statement coverage. Database queries are mocked out, masking schema mismatches. |
| `bin/`, `lib/`, `cdk.json`, root `package.json`, `tsconfig.json` | AWS CDK TypeScript infrastructure | Active CDK stack, but polluting root directory alongside Python project files. Needs consolidation into an `infra/` folder. |
| Root test scripts (`test_edge_cases.py`, `test_graph_end.py`, `test_stream*.py`) | Ad-hoc development debugging scripts | **Dead/Scratch Files.** 5 loose Python scripts in the root directory that should be codified into pytest suites in `tests/` or removed. |

### 1.2 Dead and Duplicate Code Flagged
1. **Root Scratch Scripts:** `test_edge_cases.py`, `test_graph_end.py`, `test_stream.py`, `test_stream_sim.py`, `test_stream_v2.py`.
2. **CDK Lambda Stub:** `src/lambda/agent-runner/index.py` (not invoked anywhere).
3. **Committed Runtime Artifacts:** `finos.db` (committed SQLite database with binary data), `error_log.txt` (local error dump), `logs/push.log`.
4. **Duplicate Dependencies:** `sentence-transformers>=2.7.0` listed twice in `pyproject.toml`.

---

## 2. Verbatim Reproduction of README Instructions

We executed the exact commands documented in `README.md` against a clean environment:

### 2.1 Backend & Worker Setup (Local Path)
```bash
$ python3 -m venv .venv
$ source .venv/bin/activate
$ pip install -e .
$ uvicorn finos.api.main:app --reload --port 8000
```
- **Result:** Successfully starts FastAPI server on `http://127.0.0.1:8000`.
- **Failure Condition:** If `GROQ_API_KEY` is unset or invalid in `.env`, any agent query immediately triggers an unhandled 500 error because there is no offline fallback or mock mode.

```bash
$ python src/finos/worker.py
```
- **Result:** Starts background worker process.
- **Failures Identified:**
  1. Emits Hugging Face warning on startup: `Warning: You are sending unauthenticated requests to the HF Hub. Please set a HF_TOKEN...` due to eager RAG embedding imports.
  2. In `worker.py` line 48: `evaluate_user(str(user.id))` passes integer user ID (e.g. `'1'`), whereas holdings and transaction tables reference user emails (e.g. `'demo@finos.ai'`). As a result, the worker queries empty sets for every user.
  3. If run without `pip install -e .` or `PYTHONPATH=src`, worker fails with `ModuleNotFoundError: No module named 'finos'`.

### 2.2 Docker Compose Path
```bash
$ docker-compose up -d
```
- **Failures Identified:**
  1. **Build Context Bloat (2.16 GB):** There is NO `.dockerignore` file in the project. Docker builds transfer `.venv/`, `node_modules/`, `cdk.out/`, and `finos.db` (totaling over 2.1 GB) into the Docker daemon context, slowing builds significantly and potentially leaking host platform binaries.
  2. **Backend Dockerfile Layering Inefficiency:** `Dockerfile.backend` executes `RUN pip install --no-cache-dir -e .` immediately after copying `pyproject.toml` but *before* copying `src/`.
  3. **Root Privilege Execution:** Containers run as `root` without an unprivileged `appuser`.
  4. **Compose Syntax Deprecation:** `docker-compose.yml` specifies deprecated `version: '3.8'`.

### 2.3 Frontend Setup
```bash
$ cd frontend
$ npm install
$ npm run dev
```
- **Failures Identified:**
  1. **Port Collision:** `frontend/package.json` defines `"dev": "concurrently \"vite\" \"cd ../ && .venv/bin/uvicorn finos.api.main:app --reload --port 8000\""`. Following the README (which instructs running `uvicorn` in step 1 and then running `npm run dev` in step 2) causes `uvicorn` to attempt binding port 8000 twice, crashing the frontend dev server.
  2. **Monolithic Bundle Warning:** Vite build produces a single 1.84 MB bundle (`dist/assets/index-*.js`) because Three.js, Framer Motion, and React are bundled without dynamic code splitting.

### 2.4 Test Suite
```bash
$ pytest tests/
```
- **Result:** 18 passed in 24.67s.
- **Coverage Result:** **44% total code coverage** (1,091 lines missed out of 1,932 statements).
- **Failures Identified:**
  - `tax_agent`, `debt_agent`, `portfolio_agent` tools mock the database entirely via `@patch("finos.tools.tax.execute_sql")`.
  - In a live environment, `tax.py` fails on queries to `tax_events` and `accounts` (which do not exist in the SQLModel schema).
  - `tools/db.py` swallows all query exceptions (`logger.warning("Database query failed...")`), silently returning empty lists and masking schema defects.

---

## 3. Verification of README Claims vs Reality in Code

| Feature Claim in README | Stated Capability | Reality in Code |
|---|---|---|
| **Multi-Agent Concurrent Routing** | Supervisor LLM categorizes user intents and dynamically routes them to specialized sub-agents running concurrently. | **Partially True.** LangGraph conditionally branches to agent nodes, but streaming (`agent.py`) does NOT stream tokens or node execution status in real time. It waits until `LangGraph` completes and yields a single payload. |
| **Merger Node** | Merges agent outputs into unified response and detects conflicts. | **Superficial.** The Merger node is simply another LLM prompt (`merger_node` in `supervisor.py`). It contains prompt instructions rather than deterministic arbitration logic. |
| **Local RAG Engine** | Query financial documents securely using ChromaDB and HuggingFace vectors. | **Fragile.** Hardcoded to `**/*.txt` files only; ignores PDF documents. Downloads HuggingFace models eagerly on import. Uses basic similarity search without BM25 hybrid search, reranking, source page citations, or prompt injection defenses. |
| **Autopilot Execution** | Evaluates competing tradeoffs (debt prepay vs investment) and recommends highest-yield mathematical strategy. | **Overclaimed / Non-deterministic.** There is NO algorithmic comparison engine. The LLM is instructed in natural language to "evaluate the mathematical maximum". No post-tax rate adjustments, inflation indexing, or sensitivity analysis exists in Python code. |
| **Zero-Trust Passkeys** | Passwordless biometric authentication built natively via WebAuthn. | **Security Vulnerabilities Present.** Hardcoded `RP_ID = "localhost"` and `ORIGIN = "http://localhost:5173"`. Replay attack vulnerability: challenges are never invalidated or deleted upon verification. No challenge expiration timestamp. Unauthenticated users can overwrite pending challenges for other users. |
| **Distributed Cron Worker** | Evaluates portfolio drift and debt schedules asynchronously. | **Defective Execution.** Uses `schedule` library in a simple loop. Worker passes integer `user.id` to evaluator, resulting in 0 matches against holdings tables indexed by email. |

---

## 4. Deep Security, Reliability, Observability & Architecture Review

### 4.1 Security Review
1. **Committed Secrets & Databases:**
   - `finos.db` (90 KB SQLite database containing sample user records and passkey challenges) is committed directly to the git repository.
   - `error_log.txt` (local stack trace dumps) and `logs/push.log` are committed to git.
2. **Replay & DoS Vulnerabilities in WebAuthn (`src/finos/api/auth.py`):**
   - In `verify_registration` and `verify_authentication`, the stored challenge in `PasskeyChallenge` is never removed from the database after verification.
   - Challenge generation endpoints do not require authentication or rate limits, allowing arbitrary overwrite of another user's challenge.
3. **Missing Authentication on API Endpoints:**
   - `/push/trigger-anomaly` accepts unauthenticated POST requests to send WhatsApp, Telegram, and Email alerts.
   - `/evals/results` allows unauthenticated access to system evaluation logs.
4. **SQL Injection Vector (`src/finos/tools/db.py`):**
   - While parameter substitution is used for `user_id`, `sql.replace("finos.", "")` performs raw string substitution. Tool queries risk injection if dynamic SQL strings are constructed.
5. **Prompt Injection & Unsafe RAG Retrieval:**
   - Uploaded document contents are passed raw into LLM agent contexts without delimiter escaping or prompt injection screening.

### 4.2 Reliability & Fault Tolerance
1. **Hard Dependency on External Cloud LLM:**
   - `get_llm()` directly invokes `ChatGroq(model="llama-3.3-70b-versatile")`.
   - If Groq API key is missing, network is offline, or rate limits occur, the entire backend crashes.
   - There is no offline demo mode, mock fallback, or local model support (e.g. Ollama).
2. **Error Swallowing in Database Tools:**
   - In `finos/tools/db.py`, any SQL execution failure is caught and logged as a warning, returning an empty list. This causes agents to report "no holdings found" or "no debt found" instead of alerting developers to broken database schemas.
3. **Eval Harness CI Fragility:**
   - `evals/runner.py` throws `ValueError("GROQ_API_KEY must be set. Mock execution is disabled in CI.")`. This breaks any CI build if secrets are omitted, triggering email alerts to repository owners.

### 4.3 Observability & Telemetry
1. **Disk-Based Exception Logging:**
   - `src/finos/api/main.py` writes exceptions to `"error_log.txt"` in the process working directory on every 500 error.
2. **No Metrics or Structured Tracing:**
   - Missing OpenTelemetry / Prometheus `/metrics` endpoint.
   - No request-id correlation between FastAPI logs and LangGraph execution traces.

### 4.4 Test Coverage & Engineering Discipline
- **Current Coverage:** 44% overall.
  - `src/finos/agents/graph.py`: 17% coverage.
  - `src/finos/tools/debt.py`: 35% coverage.
  - `src/finos/tools/portfolio.py`: 48% coverage.
  - `src/finos/tools/tax.py`: 46% coverage.
  - `src/finos/worker.py`: 0% coverage.
- **Hypothesis Property Tests:** 0 tests.
- **Pre-commit Health:** Ruff reports 40 lint and formatting errors.

---

## 5. Prioritized Gap Matrix

| ID | Severity | Category | Evidence (File:Line) | Planned Fix | Effort |
|---|---|---|---|---|---|
| **GAP-01** | **Blocker** | CI / Reliability | `evals/runner.py:34`, `evals/judge.py:32` (`GROQ_API_KEY must be set`) | Add deterministic offline Mock LLM provider & offline eval mode so CI passes cleanly without external API keys. | Med |
| **GAP-02** | **Blocker** | Repo Hygiene / Security | Git tracked: `finos.db`, `error_log.txt`, `logs/push.log` | Purge binary DB, error logs, and logs from git tracking; update `.gitignore` comprehensively. | Low |
| **GAP-03** | **Blocker** | Docker / Deployment | `docker-compose.yml:1`, `Dockerfile.backend:15` | Add `.dockerignore`, fix backend build caching, use multi-stage non-root build. | Med |
| **GAP-04** | **Blocker** | Code Quality / Lint | `ruff check .` (40 errors) | Fix all ruff errors (imports, line length, module headers); configure automated clean lint gate. | Low |
| **GAP-05** | **Blocker** | Worker Bug | `src/finos/worker.py:48` (`user.id` integer vs email string) | Align user lookup to query email identifiers; add unit tests for worker. | Low |
| **GAP-06** | **High** | Security (WebAuthn) | `src/finos/api/auth.py:159,195,263` | Invalidate challenge upon verification (replay defense), add challenge expiry timestamps, make RP_ID/ORIGIN configurable via env. | Med |
| **GAP-07** | **High** | Security (Auth) | `src/finos/api/main.py:68,90` | Protect `/push/trigger-anomaly` and `/evals/results` with auth dependencies. | Low |
| **GAP-08** | **High** | Correctness (Finance) | `src/finos/tools/portfolio.py:149`, `src/finos/agents/supervisor.py:56` | Implement deterministic financial engine in `src/finos/tools/` for Indian tax (New vs Old regime), LTCG/STCG, XIRR, EMI & Autopilot tradeoff math with Hypothesis tests. | High |
| **GAP-09** | **High** | AI Engineering | `src/finos/api/agent.py:56-77` | Implement true SSE token streaming + live agent progress event emission for frontend visualization. | Med |
| **GAP-10** | **High** | AI Engineering (RAG) | `src/finos/tools/rag.py:43` | Upgrade RAG to hybrid search (BM25 + Chroma), PDF/text support, chunk metadata, citations, and prompt injection screening. | High |
| **GAP-11** | **Medium** | Structure / CDK | Root `package.json`, `cdk.json`, `lib/`, `bin/` | Move CDK files into `infra/cdk/` to isolate cloud infra from app codebase. | Med |
| **GAP-12** | **Medium** | DX / Makefile | Missing unified CLI | Add comprehensive `Makefile` (`make dev`, `make test`, `make eval`, `make demo`, `make seed`). | Med |
| **GAP-13** | **Medium** | Observability | `src/finos/api/main.py:48` | Remove `error_log.txt` writing, add structured logging, timing traces, and `/metrics` endpoint. | Med |
| **GAP-14** | **Medium** | Test Coverage | 44% overall coverage | Expand test suite to >= 80% coverage on core logic, add Hypothesis property tests. | Med |
| **GAP-15** | **Low** | Frontend Polish | `frontend/package.json:7`, `frontend/src/pages/Login.tsx` | Fix `npm run dev` port conflict; add financial disclaimer banner; optimize bundle chunking. | Med |
