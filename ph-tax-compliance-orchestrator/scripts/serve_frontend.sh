#!/usr/bin/env bash
# Serve the static frontend on http://localhost:8080 with Python's built-in
# HTTP server (no Node/npm required).
set -euo pipefail
cd "$(dirname "$0")/../frontend/public"
echo "Serving frontend on http://localhost:8080 ..."
exec python3 -m http.server 8080
