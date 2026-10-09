#!/usr/bin/env bash
# Run the backend directly with uvicorn (no Docker) for fast local dev.
set -euo pipefail
cd "$(dirname "$0")/../backend"

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements.txt

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "Created backend/.env from .env.example — edit it if needed."
fi

echo "Starting backend on http://localhost:8000 (docs at /docs) ..."
exec uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
