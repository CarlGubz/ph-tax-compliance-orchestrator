#!/usr/bin/env bash
# Run the deterministic tax-tool unit tests (no LLM/network required).
set -euo pipefail
cd "$(dirname "$0")/../backend"

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements-dev.txt

pytest -v
