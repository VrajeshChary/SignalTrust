# SignalTrust

Multi-agent consensus and causal attribution protocol for financial transaction risk.

SignalTrust runs transactions through an ensemble of specialized agents (LLM reasoning and deterministic heuristic sentinels), computes aggregate consensus, calculates each agent's marginal predictive impact using directional Shapley attribution, and updates token balances and reputation scores based on verified outcomes.

---

## How It Works

1. **Telemetry Ingestion**: A transaction event (amount, location, device status, timestamp) is submitted to the engine.
2. **Signal Evaluation**: 4 specialized agents analyze the event in parallel:
   - `OpenRouterFraudAgent`: LLM-based contextual fraud reasoning (Llama 3.3 70B via OpenRouter, with deterministic local fallback).
   - `LocationRiskAgent`: Geospatial risk, impossible travel, and unverified location checks.
   - `DeviceRiskAgent`: Hardware novelty and device trust profiling.
   - `SpendingPatternAgent`: High-value deviations and velocity anomalies.
3. **Consensus & Attribution**:
   - The engine aggregates signals into a single confidence score and verdict (`FRAUD` vs. `SAFE`).
   - Causal Shapley attribution measures each agent's marginal predictive contribution toward ground truth while penalizing noise and copycat/Sybil duplication.
4. **Settlement**: Useful signals earn token rewards and reputation gains; divergent or noisy signals are penalized.

---

## Project Structure

```
SignalTrust/
├── backend/
│   ├── app/
│   │   ├── routes/         # FastAPI endpoints (/ai-analyze, /simulate, /agents, /decisions, /demo)
│   │   ├── services/       # Attribution math, settlement logic, risk agents, LLM client
│   │   ├── models/         # SQLAlchemy models (Agent, Decision)
│   │   ├── schemas/        # Pydantic validation schemas
│   │   └── database/       # DB session and setup
│   ├── tests/              # Unit & integration test suite
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── public/         # Static assets and favicon (logo.jpg)
│   ├── src/
│   │   ├── pages/      # Sandbox and monitoring interface
│   │   ├── services/   # Backend API client
│   │   └── styles/     # Custom responsive theme
│   ├── package.json
│   └── .env.example
│
└── README.md
```

---

## Quickstart

### 1. Backend

```bash
cd backend
python -m venv venv

# Windows
.\venv\Scripts\activate
# Linux/macOS
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env

uvicorn app.main:app --reload --port 8000
```

Backend API runs at `http://127.0.0.1:8000`. Interactive docs are at `http://127.0.0.1:8000/docs`.

> **Note:** Adding `OPENROUTER_API_KEY` to `backend/.env` is optional. If omitted, `OpenRouterFraudAgent` seamlessly uses a local heuristic fallback.

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env

npm run dev
```

App runs at `http://localhost:5173`.

---

## API Summary

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/ai-analyze` | Evaluate telemetry across all 4 agents, compute consensus, and settle attribution. |
| `POST` | `/simulate` | Run multi-signal consensus scenarios with custom inputs. |
| `GET` | `/agents` | List registered agents, trust ratings, and token balances. |
| `GET` | `/decisions` | Fetch historical decision audit trail. |
| `GET` | `/demo/scenarios` | Retrieve predefined simulation scenarios. |
| `POST` | `/demo/reset` | Reset all agents to default stakes (100 ST / 50 Trust) and clear decision logs. |

---

## Environment Variables

### Backend (`backend/.env`)
- `ENVIRONMENT`: `development` | `production` (default: `development`)
- `DATABASE_URL`: SQLAlchemy connection string (default: `sqlite:///./signaltrust.db`)
- `OPENROUTER_API_KEY`: OpenRouter API key for LLM reasoning (optional)
- `OPENROUTER_MODEL`: Model identifier (default: `meta-llama/llama-3.3-70b-instruct`)
- `FRONTEND_URL`: Production frontend URL for CORS origin allowlist
- `CORS_ORIGINS`: Comma-separated list of allowed origins

### Frontend (`frontend/.env`)
- `VITE_API_BASE_URL`: Backend API base URL (default: `http://127.0.0.1:8000`)

---

## Tests

```bash
# Backend unit & integration tests (22 tests)
cd backend
python -m unittest discover tests

# Frontend production build
cd frontend
npm run build
```
