# FinOS 
**Your CFO that finds you before you need it.**

![Python 3.11](https://img.shields.io/badge/Python-3.11-blue.svg?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688.svg?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB.svg?logo=react&logoColor=black)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![100% Free Stack](https://img.shields.io/badge/Stack-100%25_Free-brightgreen.svg)
FinOS is an autonomous, multi-agent financial operating system designed for Indian retail investors (architected to be extensible to US markets later). It is not just a passive dashboard—it is a proactive financial co-pilot that monitors your wealth 24/7. When an anomaly is detected, an opportunity arises, or a goal is at risk, FinOS proactively reaches out to you via WhatsApp, Email, or Web Push before you even think to check your accounts.

---

## What makes FinOS different?
Traditional apps expect you to log in, read charts, and make decisions. FinOS reverses the paradigm:
1. **Autonomous Monitoring**: Nightly background cron jobs evaluate your entire financial state against custom thresholds.
2. **Multi-Agent Architecture**: 5 specialized agents (Portfolio, Debt, Tax, Goal, Spend) operate under a Supervisor. They calculate deterministic financial realities (no LLM math hallucinations) and synthesize the advice.
3. **Proactive Push**: It texts you on WhatsApp when there's an unusual charge, or emails you a digest on Sunday with actionable insights.
4. **Conflict Resolution**: If the Debt Agent says "prepay loan" and the Portfolio Agent says "invest surplus", the Supervisor surfaces the trade-off to you—it never silently guesses what's best.

---

## Tech Stack
- **AI / LLM Orchestration**: Python 3.12, LangGraph, Pydantic v2 (Strictly typed inputs/outputs), Claude/GPT models.
- **Backend**: FastAPI, WebSockets (Real-time updates), SSE (Server-Sent Events for streaming chat).
- **Frontend**: React 18, Vite, TypeScript, Tailwind CSS (Custom Dark Mode), Recharts, Framer Motion.
- **Data**: PostgreSQL (Neon/Supabase) with `pgvector` for both the data warehouse and Memory Agent.
- **Blockchain/Web3**: `ethers.js` (Frontend wallet connection) and `web3.py` (Backend portfolio tracking).
- **Authentication**: Zero-Trust WebAuthn (Biometric Passkeys via `@simplewebauthn` and `webauthn` pip package).
- **Push Layer**: Twilio (WhatsApp Business API), Resend (Email), Web Push (Toast).
- **DevOps**: Full Dockerization (multi-stage FastAPI + Nginx React builds with `docker-compose`).
- **Observability & CI/CD**: Custom Eval Harness (Judge Model scoring Factual Accuracy & Hallucinations), GitHub Actions (PR Gate requires > 80% pass rate).

---

## The 5 Agents
1. **Supervisor Agent**: The brain. Classifies natural language intent, routes requests to sub-agents in parallel, merges outputs, and surfaces conflicts.
2. **Portfolio Agent**: Tracks allocation drifts (> 5%), SIP underperformance, and sudden market drops.
3. **Debt Agent**: Tracks EMI due dates, high credit card utilization (> 30%), and calculates interest saved on prepayments.
4. **Tax Agent**: Tracks advance tax deadlines (March 15, June 15, etc.), 80C gaps, and LTCG harvesting opportunities.
5. **Goal Agent**: Tracks progress on milestones, alerts when you fall behind, and calculates the impact of large anomalous spends on your long-term goals.
6. **Spend Agent**: Detects unusual charges (e.g. late-night large transactions), subscription anomalies, and lifestyle creep.
7. **Memory Agent (Background)**: Uses `pgvector` to remember your personal risk profile and past decisions (e.g., "User doesn't want to touch their emergency fund for investments").

---

## 🚀 How to Setup & Run Locally

### 1. Environment Variables
You need API keys to run the AI and push mechanics. However, **you can set this up for free** for a hobby project:
- **LLM**: You can get an API key from Anthropic (Claude) or use Groq (`https://console.groq.com/`) for completely free, blazing-fast LLaMA 3 models.
- **Database**: We use Postgres for everything! Use **Neon** (`neon.tech`) or **Supabase** (`supabase.com`) for a completely free Serverless Postgres database with `pgvector` built-in.
- **Email**: Use **Resend** (`resend.com`). They provide a generous free tier for sending emails without a credit card.
- **WhatsApp**: Use **Twilio** (`twilio.com`). They provide a free trial account with a Sandbox WhatsApp number.

Copy `.env.example` to `.env.local` and fill in your keys:
```bash
cp .env.example .env.local
```

### 2. Run Locally (Docker)
The easiest way to run FinOS locally is using Docker Compose. This spins up the FastAPI backend, the React/Nginx frontend, and the `pgvector` Postgres database on a dedicated local network.
```bash
docker-compose up --build
```
- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000`

### 3. Run Locally (Manual)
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

## 🌍 How to Deploy for Free

You don't need AWS to host this. You can deploy both the frontend and backend completely for free using modern serverless platforms.

### 1. Deploying the Frontend (React + Vite) on Vercel
Vercel is the easiest and fastest way to host React apps for free.
1. Push this repository to your GitHub account.
2. Go to [Vercel.com](https://vercel.com/) and sign up with GitHub.
3. Click **Add New... -> Project**.
4. Import your FinOS repository.
5. Vercel will automatically detect that it's a Vite app.
   - **Important**: Set the **Root Directory** to `frontend`.
6. Click **Deploy**. Vercel will give you a live URL (e.g., `https://finos.vercel.app`).

### 2. Deploying the Backend (FastAPI) on Render
Render offers a free tier for hosting Python web services.
1. Go to [Render.com](https://render.com/) and sign up with GitHub.
2. Click **New -> Web Service**.
3. Connect your FinOS repository.
4. Set the following:
   - **Runtime**: Python 3
   - **Build Command**: `pip install -e .`
   - **Start Command**: `uvicorn src.finos.api.agent:app --host 0.0.0.0 --port $PORT`
5. Under **Environment Variables**, add everything from your `.env.local` (Anthropic Keys, Database URLs, Twilio credentials).
6. Click **Create Web Service**. Render will give you a live API URL.

### 3. Connecting them
Once your Render backend is live, take the URL (e.g. `https://finos-api.onrender.com`) and add it to your Vercel frontend environment variables as `VITE_API_URL`. Re-deploy Vercel, and your app is live!

---

## Running the Evals (Quality Gate)
Before merging any new changes to the agent logic, you must pass the 50-case evaluation suite.
```bash
# Run the smoke suite locally
python evals/runner.py --smoke

# Run the full 50-case suite
python evals/runner.py --full
```
If the judge model scores the factual accuracy or routing accuracy below 80%, the GitHub CI/CD Action will block your PR. You can visualize the historical pass rates and hallucination indexes on the `/evals` page of the frontend.
