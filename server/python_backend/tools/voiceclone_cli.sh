#!/usr/bin/env bash
# Simple wrapper for calling an external voice-clone CLI using the VOICECLONE_CMD template.
# Usage: set VOICECLONE_CMD environment variable, for example:
# export VOICECLONE_CMD='python /opt/rvc/infer.py --ref {ref} --out {out} --text "{text}"'
# Then run this script with: ./tools/voiceclone_cli.sh /path/to/ref /path/to/out "your text"

REF="$1"
OUT="$2"
#!/usr/bin/env bash
# Robust wrapper for calling an external voice-clone CLI using the VOICECLONE_CMD template.
# Usage: set VOICECLONE_CMD environment variable and call this script with:
# ./tools/voiceclone_cli.sh /path/to/ref /path/to/out "your text" [speaker]

set -euo pipefail

REF="$1"
OUT="$2"
TEXT="$3"
SPEAKER="${4-}"

if [ -z "$REF" ] || [ -z "$OUT" ] || [ -z "$TEXT" ]; then
  echo "usage: $0 <ref> <out> <text> [speaker]" >&2
  exit 2
fi

if [ -z "${VOICECLONE_CMD-}" ]; then
  echo "VOICECLONE_CMD not set. Export VOICECLONE_CMD='python /path/to/infer.py --ref {ref} --out {out} --text \"{text}\"'" >&2
  exit 2
fi

# Build command by substituting placeholders. Use a safe delimiter for replacement.
CMD_TEMPLATE="$VOICECLONE_CMD"
# Escape inserted values so unquoted paths (including spaces) are handled safely.
REF_ESC=$(printf '%q' "$REF")
OUT_ESC=$(printf '%q' "$OUT")
TEXT_ESC=$(printf '%q' "$TEXT")
SPEAKER_ESC=$(printf '%q' "$SPEAKER")

# Replace placeholders with shell-escaped values. Users can still provide their own quoting
# inside VOICECLONE_CMD if they prefer a different behavior.
CMD=${CMD_TEMPLATE//\{ref\}/$REF_ESC}
CMD=${CMD//\{out\}/$OUT_ESC}
CMD=${CMD//\{text\}/$TEXT_ESC}
CMD=${CMD//\{speaker\}/$SPEAKER_ESC}

echo "[voiceclone_cli] Running: $CMD" >&2

# Allow optional timeout via env var (seconds). Default: 120s
TIMEOUT="${VOICECLONE_CMD_TIMEOUT-120}"

# Prepare a log path under local_storage if available
BASE_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOG_DIR="$BASE_DIR/local_storage/data/voiceclone-logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/$(date -u +%Y%m%dT%H%M%SZ)-$(basename "$OUT").log"

# Run the command with timeout (uses `timeout` if available). Capture stdout/stderr.
if command -v timeout >/dev/null 2>&1; then
  # POSIX timeout
  (set -o pipefail; timeout -s TERM "$TIMEOUT" bash -lc "$CMD") >"$LOG_FILE" 2>&1 || RC=$?
else
  # fallback: run directly (may hang if runtime blocks)
  (set -o pipefail; bash -lc "$CMD") >"$LOG_FILE" 2>&1 || RC=$?
fi

RC=${RC-0}
echo "[voiceclone_cli] exit_code=$RC, log=$LOG_FILE" >&2
if [ "$RC" -ne 0 ]; then
  echo "[voiceclone_cli] Command failed (exit $RC). See $LOG_FILE for details." >&2
  exit "$RC"
fi

if [ ! -f "$OUT" ]; then
  echo "[voiceclone_cli] Completed but output file not found: $OUT" >&2
  echo "[voiceclone_cli] See log: $LOG_FILE" >&2
  exit 3
fi

echo "[voiceclone_cli] Success. Output: $OUT" >&2
exit 0
