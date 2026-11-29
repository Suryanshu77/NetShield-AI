# Architecture

Frontend (React SPA, Vite) communicates with FastAPI backend via Axios and WebSockets.

Backend layers:
- `core/`: config, security, permissions, dependencies
- `db/`: SQLAlchemy models, sessions, seed
- `schemas/`: Pydantic contracts
- `services/`: business logic (auth, directory, audit, monitoring, datasets, ML)
- `routes/`: API and WebSocket endpoints

Database: PostgreSQL (SQLite for tests). Models: users, sessions, teams, audit logs, capture sessions, packet records, traffic stats, dataset runs, ML models, training runs, predictions, alerts, incidents.

Real-time: WebSocket `/ws/monitoring` broadcasts packet/stats updates from capture thread via bound event loop.
