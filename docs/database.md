# Database Schema

Tables:
- users, user_sessions, teams, team_members, audit_logs
- capture_sessions, packet_records, traffic_stats, dataset_runs
- ml_models, training_runs, predictions, alerts, incidents

Migrations are in `backend/alembic/versions/`. Run `python -m alembic upgrade head`.

Tests use an isolated SQLite file `.test_netshield.db` and never touch PostgreSQL.
