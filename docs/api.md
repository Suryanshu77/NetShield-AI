# API Overview

Base URL: `http://127.0.0.1:8000`

Auth: `POST /login`, `POST /logout`, `GET /auth/me`

Users/Teams/Audit: `/users`, `/teams`, `/audit-logs`, `/audit-logs/count`

Monitoring: `/monitoring/interfaces`, `/monitoring/capture/*`, `/monitoring/datasets/*`, `/monitoring/overview`, `/monitoring/timeline`, `/monitoring/packets`, `/monitoring/packets/export`

WebSocket: `/ws/monitoring?token=<jwt>`

ML: `/ml/models`, `/ml/train`, `/ml/training-runs`, `/ml/predict`, `/ml/predictions`

Alerts/Incidents: `/alerts`, `/incidents`

Analytics: `/analytics/summary`, `/analytics/risk-distribution`

Interactive docs: `/docs`
