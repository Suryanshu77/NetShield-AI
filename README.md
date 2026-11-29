# NetShield AI

AI-powered Network Anomaly Detection & Threat Monitoring System (Security Operations Center platform).

## Architecture

- **Frontend:** React 19 + Vite + Tailwind CSS 4 + React Router 7 + Axios (`frontend/`)
- **Backend:** Python 3.14 + FastAPI + SQLAlchemy 2 + Alembic + Pydantic (`backend/`)
- **Database:** PostgreSQL 16
- **ML / Network:** scikit-learn, pandas, numpy, Scapy, psutil (integrated in later milestones)

```
frontend (React SPA :5173)
   │ axios + JWT bearer
   ▼
backend (FastAPI :8000)
   ├── core/       config, security (bcrypt + JWT), permissions (RBAC), dependencies
   ├── db/         SQLAlchemy engine/session, models, seed
   ├── schemas/    Pydantic request/response contracts
   ├── services/   business logic (auth, directory, audit)
   ├── routes/     thin API layer
   └── storage/    datasets, packet captures, model artifacts
   ▼
PostgreSQL
```

## Quick start

### 1. Database

```bash
docker compose up -d postgres
```

### 2. Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
copy .env.example .env       # then edit values (set a real NETSHIELD_SECRET_KEY)
python -m alembic upgrade head
uvicorn main:app --reload --port 8000
```

On first boot the app creates tables and seeds demo users/teams (skip if data exists).

### 3. Frontend

```bash
cd frontend
npm install
npm run dev                  # http://localhost:5173
```

### Seeded demo accounts

| Email | Password | Role |
|---|---|---|
| admin@gmail.com | admin123 | Admin |
| rahul@gmail.com | 123456 | Security Analyst |

> Demo credentials only. Change or remove them before any real deployment.

## Environment variables (backend/.env)

| Variable | Purpose | Default |
|---|---|---|
| `NETSHIELD_DATABASE_URL` | SQLAlchemy database URL | local postgres |
| `NETSHIELD_SECRET_KEY` | JWT signing secret | dev placeholder |
| `NETSHIELD_ACCESS_TOKEN_EXPIRE_MINUTES` | JWT lifetime | 60 |
| `NETSHIELD_CORS_ORIGINS` | Comma-separated allowed origins | `http://localhost:5173` |
| `NETSHIELD_ENVIRONMENT` | `development` / `production` / `test` | `development` |
| `NETSHIELD_DEBUG` | Expose error details | `false` |

**Never commit a real `.env` or reuse the dev secret in production.**

## RBAC

| Permission | Admin | Security Analyst |
|---|---|---|
| users:read / teams:read / audit:read | ✓ | ✓ |
| users:write / teams:write | ✓ | — |
| monitoring, alerts, incidents, ML read | ✓ | ✓ |
| ML training, settings | ✓ | — |

Enforced server-side via `core/deps.py::require_permission`; the frontend only hides UI.

## Testing

```bash
cd backend
python -m pytest tests/ -q
```

Tests run against a dedicated SQLite file (`.test_netshield.db`) and never touch PostgreSQL.

## API overview (v1 base: `/`)

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/login` | — | Authenticate, returns JWT |
| POST | `/logout` | Bearer | Revoke current session |
| GET | `/auth/me` | Bearer | Current user |
| GET/POST | `/users` | Bearer (write: Admin) | List / create users |
| PUT/DELETE | `/users/{id}` | Bearer (Admin) | Update / delete user |
| GET/POST | `/teams` | Bearer (write: Admin) | List / create teams |
| PUT/DELETE | `/teams/{id}` | Bearer (Admin) | Update / delete team |
| GET/POST | `/audit-logs` | Bearer | Read / write audit entries |
| GET | `/audit-logs/count` | Bearer | Audit event count |
| GET | `/ml/models` | Bearer | List trained ML models |
| POST | `/ml/train` | Bearer (Admin) | Train anomaly/attack model |
| POST | `/ml/predict` | Bearer | Run prediction on a dataset |
| GET | `/alerts` | Bearer | List security alerts |
| GET/POST | `/incidents` | Bearer | List / create incidents |
| GET | `/analytics/summary` | Bearer | Analytics summary |

Interactive docs: `http://localhost:8000/docs`

## Migrations

```bash
python -m alembic revision --autogenerate -m "describe change"
python -m alembic upgrade head
```

`alembic/env.py` reads the URL from application settings (`NETSHIELD_DATABASE_URL`).
