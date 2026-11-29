#!/bin/sh
set -e

cd "$(dirname "$0")"

# Build the React frontend if Node.js is available on the platform.
if command -v npm >/dev/null 2>&1 && [ -f frontend/package.json ]; then
  cd frontend
  npm install
  npm run build
  cd ..
fi

cd backend
python -m alembic upgrade head
exec python -m uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}" --no-use-colors
