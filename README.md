<div align="center">
  <br />
  <h1>💸 FinOS</h1>
  <p>
    <strong>Your autonomous CFO that finds you before you need it.</strong>
  </p>
  <br />

  ![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg?style=for-the-badge&logo=python&logoColor=white)
  ![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688.svg?style=for-the-badge&logo=fastapi&logoColor=white)
  ![React](https://img.shields.io/badge/React-18-61DAFB.svg?style=for-the-badge&logo=react&logoColor=black)
  ![LangGraph](https://img.shields.io/badge/LangGraph-AI-FF9900.svg?style=for-the-badge&logo=openai&logoColor=white)
  ![Docker](https://img.shields.io/badge/Docker-Enabled-2496ED.svg?style=for-the-badge&logo=docker&logoColor=white)
  
  <br />
</div>

FinOS is an **autonomous, multi-agent financial operating system** designed for Indian retail investors (architected to be extensible globally). It is not just a passive dashboard—it is a proactive financial co-pilot that monitors your wealth 24/7. When an anomaly is detected, an opportunity arises, or a goal is at risk, FinOS proactively reaches out to you via WhatsApp, Email, or Web Push before you even think to check your accounts.

---

## ✨ Features

- 🧠 **LangGraph Agentic Network**: 5 specialized agents (Portfolio, Debt, Tax, Goal, Spend) operate under a Router/Supervisor. They calculate deterministic financial realities (no LLM math hallucinations) and synthesize the advice.
- 🔐 **Zero-Trust WebAuthn**: Complete passwordless authentication using TouchID / FaceID (Biometric Passkeys).
- ⛓️ **Blockchain Integration**: Directly connect MetaMask via `ethers.js` to track crypto portfolios alongside traditional fiat assets via `web3.py`.
- 📱 **Autonomous Push Engine**: Background tasks that can autonomously text you via WhatsApp (Twilio) or Email (Resend) upon detecting severe portfolio drift or unusual spends.
- ⚖️ **LLM-as-a-Judge Evals**: A built-in evaluation framework that scores agent responses for hallucination and routing accuracy before code reaches production.
- 🐳 **Instantly Deployable**: Fully dockerized backend and frontend.

---

## 🏗️ Architecture

```mermaid
graph TD
    User([User / Browser]) <-->|WebAuthn & UI| Frontend[React / Vite Frontend]
    Frontend <-->|REST / SSE| Backend[FastAPI Backend]

    subgraph LangGraph AI Engine
        Supervisor[Supervisor Agent]
        Supervisor --> Portfolio[Portfolio Agent]
        Supervisor --> Tax[Tax Agent]
        Supervisor --> Debt[Debt Agent]
        Supervisor --> Goal[Goal Agent]
        Supervisor --> Spend[Spend Agent]
    end

    Backend <--> Supervisor
    
    subgraph Data Layer
        DB[(PostgreSQL + pgvector)]
        MemoryAgent[Memory Agent]
    end
    
    Backend <--> DB
    Supervisor <--> MemoryAgent
    MemoryAgent <--> DB

    subgraph Push Engine
        Cron[Anomaly Detector] --> Twilio(WhatsApp)
        Cron --> Resend(Email)
    end
    
    Backend -.-> Cron
```

---

## 🛠️ Tech Stack

### AI / LLM Orchestration
- **Python 3.12**, **LangGraph**, **Pydantic v2** (Strictly typed inputs/outputs), **Claude/GPT models**.
- Custom Eval Harness (Judge Model scoring Factual Accuracy & Hallucinations).

### Backend
- **FastAPI**, **WebSockets** (Real-time updates), **SSE** (Server-Sent Events for streaming chat).
- **PostgreSQL** (Neon/Supabase) with `pgvector` for both the data warehouse and Memory Agent.
- **Web3.py** for backend blockchain analytics.
- **Twilio** & **Resend** for Push Notifications.

### Frontend
- **React 18**, **Vite**, **TypeScript**, **Tailwind CSS** (Custom Dark Mode).
- **Recharts** (Data Visualization), **Framer Motion** (Micro-animations).
- `@simplewebauthn` for Biometric Passkeys.
- `ethers.js` for Wallet Connections.

---

## 🚀 Getting Started

You can run FinOS entirely via Docker.

### 1. Environment Variables
Copy the `.env.example` file and add your keys (you can use mock keys for local testing):
```bash
cp .env.example .env.local
```
*(Tip: Use Groq for free LLaMA 3 models, Neon/Supabase for free Postgres, and Twilio Sandbox for free WhatsApp testing).*

### 2. Run with Docker Compose
Spin up the FastAPI backend, the React/Nginx frontend, and the local `pgvector` database instantly:
```bash
docker-compose up --build
```
- **Frontend**: [http://localhost:5173](http://localhost:5173)
- **Backend API**: [http://localhost:8000](http://localhost:8000)

### 3. Run Manually (Optional)
If you prefer not to use Docker:
```bash
# Terminal 1: Backend
python -m venv .venv
source .venv/bin/activate
pip install -e .
uvicorn finos.api.main:app --reload

# Terminal 2: Frontend
cd frontend
npm install
npm run dev
```

---

## 🧪 Evals (Quality Gate)
Before merging any new changes to the agent logic, you must pass the evaluation suite.
```bash
# Run the smoke suite locally
python evals/runner.py --smoke

# Run the full 50-case suite
python evals/runner.py --full
```
*Note: If the judge model scores accuracy below 80%, the GitHub CI/CD Action will block your PR.*

---
<div align="center">
  <i>Designed and built for the modern autonomous era.</i>
</div>
