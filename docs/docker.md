# Docker Deployment

```bash
docker compose up --build
```

Services: postgres, backend (port 8000), frontend (port 5173).

Backend runs Alembic migrations on startup. Storage persisted via Docker volume.

Set `NETSHIELD_SECRET_KEY` in environment for production.
