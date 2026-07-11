<div align="center">

  <h1>FinOS</h1>
  <p><strong>An autonomous, multi-agent financial operating system for the Indian market.</strong></p>

  [![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
  [![React 19](https://img.shields.io/badge/React-19-black.svg?logo=react)](https://react.dev/)
  [![LangGraph](https://img.shields.io/badge/LangGraph-Enabled-orange.svg)](https://python.langchain.com/docs/langgraph/)
  [![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg?logo=fastapi)](https://fastapi.tiangolo.com/)
  [![WebAuthn](https://img.shields.io/badge/Security-WebAuthn-brightgreen.svg)](https://webauthn.io/)
</div>

<br />

**FinOS** is a localized financial operating system driven by a network of specialized AI agents. It leverages LangGraph to coordinate distinct sub-agents—from Portfolio optimization and Tax harvesting to document querying via a fully local RAG engine.

Designed specifically for the Indian financial context, FinOS operates on a modern passwordless authentication model utilizing biometric passkeys (WebAuthn).

---

## ✨ Key Features

- 🤖 **Multi-Agent Orchestration**: A central Supervisor LLM categorizes user intents and dynamically routes them to specialized sub-agents running concurrently.
- 📚 **Local RAG Engine**: Upload financial policies or statements to the `data/documents` folder. The Knowledge Agent generates secure answers using ChromaDB and HuggingFace embedded vectors.
- 📊 **Autopilot Execution**: FinOS evaluates competing financial tradeoffs (e.g., debt prepay vs equity investment) and recommends the highest-yield mathematical strategy.
- 🔐 **Zero-Trust Passkeys**: Passwordless biometric authentication built natively into the app, eliminating credential theft vectors.
- 🎨 **Modern UI/UX**: Next-generation frontend built with React, Vite, Framer Motion, and Three.js for a seamless user experience.

## 🏗 Architecture

FinOS is built on a distributed agent state machine powered by **LangGraph**, communicating with a **FastAPI** backend and a **Vite/React** frontend.

```mermaid
graph TD
    User(["User Request"]) --> Supervisor["Supervisor Agent"]

    Supervisor --> |"Analyze Markets"| Portfolio["Portfolio Agent"]
    Supervisor --> |"Tax Harvesting"| Tax["Tax Agent"]
    Supervisor --> |"Query Docs"| Knowledge["Knowledge Agent (RAG)"]
    Supervisor --> |"Loans"| Debt["Debt Agent"]

    Portfolio --> ToolNode[(Tools Node)]
    Tax --> ToolNode
    Knowledge --> ToolNode
    Debt --> ToolNode

    ToolNode --> Portfolio
    ToolNode --> Tax
    ToolNode --> Knowledge
    ToolNode --> Debt

    Portfolio --> Merger{Merger Node}
    Tax --> Merger
    Knowledge --> Merger
    Debt --> Merger

    Merger --> FinalAnswer(["Final Response"])
```

## 🚀 Quick Start

### 1. Backend & Worker Setup

FinOS can be run via Docker or locally.

**Option A: Docker Compose (Recommended)**
```bash
# Start the entire distributed stack (Postgres, Redis, FastAPI, Worker)
docker-compose up -d
```

**Option B: Local Setup**
```bash
# 1. Create a virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

# 2. Start the FastAPI server
uvicorn finos.api.main:app --reload --port 8000

# 3. Start the background worker (optional, for cron evaluation)
python src/finos/worker.py
```

### 2. Frontend Setup

```bash
# 1. Navigate to the frontend directory
cd frontend

# 2. Install dependencies
npm install

# 3. Start the Vite dev server
npm run dev
```

Visit `http://localhost:5173` to interact with your autonomous financial advisor!

## 🧪 Testing

FinOS includes a comprehensive test suite covering API integration, routing logic, and core utilities.

```bash
pytest tests/
```

---
<div align="center">
  <p>Built with ❤️ for modern financial management.</p>
</div>
