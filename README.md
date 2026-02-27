# 🎛️ Agent Control Room

> Comprehensive AI Agent Monitoring, Quality Evaluation & Debugging Platform

A full-stack observability platform for monitoring AI agents in production — featuring real-time dashboards, distributed tracing, quality evaluation (Ragas + DeepEval), step-by-step replay debugging, cost analytics, and multi-agent orchestration support.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                        Next.js Frontend                          │
│   Dashboard │ Agents │ Runs │ Replay │ Quality │ Analytics       │
└─────────────────────────┬────────────────────────────────────────┘
                          │ REST + WebSocket
┌─────────────────────────┴────────────────────────────────────────┐
│                     FastAPI Backend (Uvicorn)                     │
│  Auth │ Agents │ Runs │ Quality │ Replay │ Notifications │ OTEL  │
└───┬──────────┬──────────┬──────────┬─────────────────────────────┘
    │          │          │          │
    ▼          ▼          ▼          ▼
PostgreSQL   Redis    Celery      Jaeger
 (Data)    (Cache/    Workers    (Tracing)
            PubSub)
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | FastAPI 0.115, Python 3.12, SQLAlchemy 2.0 (async) |
| **Database** | PostgreSQL 15 with asyncpg |
| **Async Tasks** | Celery 5.4 + Redis 7 |
| **Tracing** | OpenTelemetry → Jaeger |
| **Frontend** | Next.js 14, React 18, TypeScript, TailwindCSS |
| **Charts** | Recharts |
| **Quality** | Ragas + DeepEval |
| **Auth** | JWT + RBAC (admin/operator/viewer) |
| **Deployment** | Docker, GCP Cloud Run |
| **CI/CD** | GitHub Actions |

## Features

- **Real-time Dashboard** — Live stats, run status distribution, token usage, quality overview
- **Agent Management** — Register, configure, and monitor multiple AI agents
- **Run Monitoring** — Paginated run history with filtering by status, agent, date range
- **Step-by-Step Replay** — Debug failed runs with playback controls, state diffs, error highlighting
- **Quality Evaluation** — Ragas (faithfulness, relevancy, correctness) + DeepEval (hallucination, bias, toxicity)
- **Cost Analytics** — Per-model cost breakdown, trend analysis, optimization recommendations
- **Distributed Tracing** — OpenTelemetry instrumentation with Jaeger UI
- **Real-time Notifications** — WebSocket delivery via Redis PubSub
- **RBAC** — Role-based access control (admin, operator, viewer)
- **Celery Task Monitor** — Flower dashboard for background task visibility

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Git

### 1. Clone & Configure

```bash
git clone <repo-url> agent-control-room
cd agent-control-room
cp backend/.env.example backend/.env
# Edit .env with your settings
```

### 2. Start with Docker Compose

**Production mode:**
```bash
docker compose up -d
```

**Development mode (with hot-reload):**
```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up
```

### 3. Access Services

| Service | URL |
|---------|-----|
| **Frontend** | http://localhost:3000 |
| **Backend API** | http://localhost:8000 |
| **API Docs** | http://localhost:8000/docs |
| **Jaeger UI** | http://localhost:16686 |
| **Flower** | http://localhost:5555 |

## API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login, receive JWT |
| GET | `/api/v1/auth/me` | Current user profile |

### Agents
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/agents` | List all agents |
| POST | `/api/v1/agents` | Create agent |
| GET | `/api/v1/agents/{id}` | Get agent details |
| PUT | `/api/v1/agents/{id}` | Update agent |
| DELETE | `/api/v1/agents/{id}` | Delete agent |

### Runs
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/runs` | List runs (paginated + filtered) |
| POST | `/api/v1/runs` | Create run |
| GET | `/api/v1/runs/{id}` | Get run with steps |
| GET | `/api/v1/runs/{id}/steps` | Get run steps |
| GET | `/api/v1/runs/{id}/timeline` | Get run timeline |

### Quality
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/quality/checks` | List quality checks |
| POST | `/api/v1/quality/trigger` | Trigger evaluation |
| GET | `/api/v1/quality/summary` | Quality summary stats |

### Replay
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/replay/{run_id}` | Get full replay data |
| GET | `/api/v1/replay/{run_id}/step/{n}` | Get specific step |

### Analytics
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/analytics/costs` | Cost analytics |
| GET | `/api/v1/analytics/tokens` | Token usage breakdown |
| GET | `/api/v1/analytics/optimization` | Cost optimization insights |

### Dashboard
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/dashboard/stats` | Aggregate statistics |
| GET | `/api/v1/dashboard/recent-runs` | Recent runs |
| GET | `/api/v1/dashboard/status-distribution` | Status pie chart data |

## Project Structure

```
agent-control-room/
├── backend/
│   ├── app/
│   │   ├── api/           # Route handlers (8 routers)
│   │   ├── celery_app/    # Celery config + background tasks
│   │   ├── models/        # SQLAlchemy ORM models
│   │   ├── quality/       # Ragas + DeepEval evaluators
│   │   ├── schemas/       # Pydantic request/response schemas
│   │   ├── services/      # Auth, notifications, replay
│   │   ├── tracing/       # OpenTelemetry setup
│   │   ├── config.py      # Settings (pydantic-settings)
│   │   ├── database.py    # Async SQLAlchemy engine
│   │   └── main.py        # FastAPI app entry point
│   ├── alembic/           # Database migrations
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/           # Next.js App Router pages
│   │   ├── components/    # Reusable UI components
│   │   └── lib/           # API client, utilities
│   ├── Dockerfile
│   └── package.json
├── .github/workflows/     # CI/CD pipelines
├── docker-compose.yml     # Production compose
├── docker-compose.dev.yml # Dev overrides
└── README.md
```

## GCP Deployment

### Required GitHub Secrets

| Secret | Description |
|--------|-------------|
| `GCP_PROJECT_ID` | Google Cloud project ID |
| `GCP_SA_KEY` | Service account JSON key |
| `DATABASE_URL` | PostgreSQL connection string (Cloud SQL) |
| `SYNC_DATABASE_URL` | Sync PostgreSQL connection string |
| `REDIS_URL` | Redis connection string (Memorystore) |
| `CELERY_BROKER_URL` | Celery broker URL |
| `CELERY_RESULT_BACKEND` | Celery result backend URL |
| `SECRET_KEY` | JWT signing secret |

### Free-Tier Optimized

- Cloud Run with **min-instances=0** (scale to zero)
- **256Mi–512Mi** memory allocation
- **Max 2 instances** to stay within limits
- Badger storage for Jaeger (no Elasticsearch needed)

## Development

```bash
# Backend only
cd backend
python -m venv .venv
.venv/Scripts/activate       # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend only
cd frontend
npm install
npm run dev

# Run tests
cd backend && pytest tests/ -v
cd frontend && npm run lint
```

## License

MIT
