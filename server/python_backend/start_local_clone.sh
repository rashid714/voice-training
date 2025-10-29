#!/usr/bin/env bash
set -euo pipefail

# start_local_clone.sh
# Export a VOICECLONE_CMD that points to the shipped `rvc_infer_concrete.py` wrapper
# and then start the FastAPI backend using `start.sh`.

ROOT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
WRAPPER="$ROOT_DIR/rvc_infer_concrete.py"

if [ ! -f "$WRAPPER" ]; then
  echo "Error: expected wrapper at $WRAPPER not found." >&2
  exit 1
fi

# If the user already set VOICECLONE_CMD, respect it. Otherwise export a sensible default.
if [ -z "${VOICECLONE_CMD-}" ]; then
  # Use single-quoted template to preserve expansions later in Python formatting
  export VOICECLONE_CMD="python '$WRAPPER' --ref {ref} --out {out} --text '{text}'"
  echo "Exported VOICECLONE_CMD=... pointing to $WRAPPER"
else
  echo "Using existing VOICECLONE_CMD from environment."
fi

echo "Starting Python backend (FastAPI) with VOICECLONE_CMD set."
cd "$ROOT_DIR"
exec bash start.sh
