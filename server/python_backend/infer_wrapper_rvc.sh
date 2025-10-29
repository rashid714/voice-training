#!/usr/bin/env bash
# infer_wrapper_rvc.sh
# Concrete wrapper for common RVC-WebUI-style setups. Edit the variables below to match your installation.

set -euo pipefail

# --- Configuration (EDIT THESE) ---
# Absolute path to your RVC repo root (where you installed the RVC WebUI)
RVC_ROOT="/Users/you/rvc-webui"

# Path to the Python executable inside that repo's venv (if any)
RVC_PYTHON="$RVC_ROOT/.venv/bin/python"

# Inference script path in the RVC repo (edit to match your fork)
INFER_SCRIPT="$RVC_ROOT/infer.py"

# ----------------------------------

usage(){
  echo "Usage: $0 --ref /path/to/ref.wav --out /path/to/out.wav --text 'Hello world'"
  exit 2
}

REF=""
OUT=""
TEXT=""
while [[ $# -gt 0 ]]; do
  case $1 in
    --ref) REF="$2"; shift 2;;
    --out) OUT="$2"; shift 2;;
    --text) TEXT="$2"; shift 2;;
    -h|--help) usage ;;
    *) shift;;
  esac
done

if [[ -z "$REF" || -z "$OUT" || -z "$TEXT" ]]; then
  usage
fi

echo "Running RVC infer wrapper"
echo "RVC_ROOT=$RVC_ROOT"
echo "REF=$REF"
echo "OUT=$OUT"

# Activate repo venv if it exists
if [[ -x "$RVC_PYTHON" ]]; then
  PYTHON="$RVC_PYTHON"
else
  PYTHON=python3
fi

if [[ ! -f "$INFER_SCRIPT" ]]; then
  echo "Warning: infer script not found at $INFER_SCRIPT"
  echo "Edit infer_wrapper_rvc.sh to point to your repo's inference script."
  exit 1
fi

# Example call - adjust flags to match your infer script's arguments
"$PYTHON" "$INFER_SCRIPT" --in_audio "$REF" --text "$TEXT" --out "$OUT"

echo "Done. Output should be at: $OUT"
