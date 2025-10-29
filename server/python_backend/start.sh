#!/usr/bin/env bash
set -euo pipefail

# Quick start script for the Python FastAPI backend.
# Creates a local venv (in server/python_backend/.venv), installs requirements and runs uvicorn.

ROOT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
cd "$ROOT_DIR"

echo "[start.sh] Root dir: $ROOT_DIR"

if [ ! -d ".venv" ]; then
  echo "[start.sh] Creating virtualenv at $ROOT_DIR/.venv"
  python3 -m venv .venv
fi

echo "[start.sh] Activating virtualenv"
source .venv/bin/activate

# Load .env if present (so users can store GOOGLE_API_KEY / OPENAI_API_KEY locally)
if [ -f ".env" ]; then
  echo "[start.sh] Loading environment variables from .env"
  # Export all variables in .env into the environment for the process
  set -o allexport
  # shellcheck disable=SC1091
  source .env
  set +o allexport
fi

echo "[start.sh] Upgrading pip and installing requirements (this may take a minute)"
python -m pip install --upgrade pip setuptools wheel || true
if [ -f requirements.txt ]; then
  # retry installation to avoid transient network failures
  python -m pip install -r requirements.txt || {
    echo "[start.sh] Failed to install requirements on first try, retrying once..."
    sleep 1
    python -m pip install -r requirements.txt
  }
fi

echo "[start.sh] Starting FastAPI uvicorn server on http://0.0.0.0:3002"
echo "[start.sh] If VS Code Pylance shows missing imports, set the workspace interpreter to $ROOT_DIR/.venv/bin/python"
exec uvicorn main:app --reload --host 0.0.0.0 --port 3002
