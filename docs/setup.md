# NetShield AI – Setup Guide

## Prerequisites
- Python 3.12+
- Node.js 20+
- PostgreSQL 16 (or Docker)
- Windows: Npcap + Administrator privileges for live capture

## Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m alembic upgrade head
python scripts/generate_sample_dataset.py
uvicorn main:app --reload --port 8000
```

## Frontend
```bash
cd frontend
npm install
npm run dev
```

## Demo accounts
- admin@gmail.com / admin123 (Admin)
- rahul@gmail.com / 123456 (Security Analyst)

## Optional: real datasets
Place CICIDS2017 or UNSW-NB15 CSV files in `backend/storage/datasets/`. The loaders accept common column aliases.
